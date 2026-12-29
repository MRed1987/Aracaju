"""Match mapped dwellings to the exact saved blocks before adding reversible facade details."""
import sys,math,json,collections,functools,zipfile,hashlib,importlib.util
from pathlib import Path
import numpy as np
from shapely import Polygon,Point,LineString,STRtree,contains_xy
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('street33_planner',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'planner.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from nbt import *
from models import models
Terrain,project,ROAD,PAVE,GRAY,GARDEN,SITE,PLAIN,PREFIX,sha,write,face,rotate,quaternion_y,route_points,cell=[getattr(old,k) for k in ('Terrain','project','ROAD','PAVE','GRAY','GARDEN','SITE','PLAIN','PREFIX','sha','write','face','rotate','quaternion_y','route_points','cell')]
BASE_SHA='3b3b8f4f18138416d7abddca5315fb2c7411b713bf02a55080475f25396ff25f'
OUT='Aracaju_Neighborhood_Character_v3.4.0.zip'
RES={'house','detached','terrace','semidetached_house','apartments','residential','dormitory'}
GEO=models()
def shell(b):
 return b.endswith(('_concrete','_terracotta','_wool','_planks','_bricks')) or b in {'terracotta','smooth_stone','stone_bricks','bricks','mud_bricks','smooth_sandstone','sandstone','quartz_block','smooth_quartz','calcite','iron_block','deepslate_tiles','polished_andesite'}
def roof(b):return shell(b) or b.endswith(('_slab','_stairs')) or 'glass' in b
def sample(poly,cap=28):
 if poly.is_empty:return []
 x0,z0,x1,z1=poly.bounds
 x=np.arange(math.floor(x0),math.ceil(x1));z=np.arange(math.floor(z0),math.ceil(z1))
 if len(x)*len(z)>150000:return []
 xx,zz=np.meshgrid(x,z);mask=contains_xy(poly,xx+.5,zz+.5);p=np.column_stack((xx[mask],zz[mask]))
 if len(p)>cap:p=p[np.linspace(0,len(p)-1,cap,dtype=int)]
 return [tuple(map(int,v)) for v in p]
def palette(b,t,id):
 # Source colour or the actual saved facade, otherwise restrained variations.
 s=(t.get('building:colour','')+' '+b).lower()
 for a,c in [('light_blue','aqua'),('cyan','aqua'),('blue','aqua'),('green','sage'),('orange','terracotta'),('red','terracotta'),('pink','pink'),('purple','lavender'),('yellow','ochre'),('brown','terracotta'),('white','ivory'),('gray','ivory'),('grey','ivory')]:
  if a in s:return c
 return ('ivory','terracotta','sage','ochre','aqua')[id%5]
def volumes(model,pos,yaw):
 """Conservative cell union for real cuboids at their world transform. AABB for rotated plots."""
 out=set();p=np.array(pos)
 for o in GEO[model]['parts']:
  a,b=o['from'],o['to'];pts=[]
  for x in (a[0],b[0]):
   for z in (a[2],b[2]):
    u,v=rotate((x,z),yaw);pts.extend(([u,a[1],v],[u,b[1],v]))
  q=np.asarray(pts)+p;l=q.min(axis=0);h=q.max(axis=0)
  for X in range(math.floor(l[0]+1e-5),math.ceil(h[0]-1e-5)):
   for Y in range(math.floor(l[1]+1e-5),math.ceil(h[1]-1e-5)):
    for Z in range(math.floor(l[2]+1e-5),math.ceil(h[2]-1e-5)):out.add((X,Y,Z))
 return out
class Saved(Terrain):
 @functools.lru_cache(maxsize=300000)
 def roof_top(self,x,z):
  try:
   c=self.chunk(x//16,z//16);key=x//16,z//16
   if key not in self.hm:self.hm[key]=unpack_longs(get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE'),12,256).reshape(16,16)+int(get(c.d,'yPos',-127))*16-1
   y=int(self.hm[key][z%16,x%16]);b=c.get(x,y,z)
   return c.top(x,z) if b in AIR else (y,b)
  except (ValueError,TypeError,FileNotFoundError):return -9999,'air'
class Plan:
 def __init__(self,base,work):
  assert sha(base)==BASE_SHA
  self.z=zipfile.ZipFile(base);self.work=work;self.one=json.loads(self.z.read(PREFIX+'arnis_one_world.json'));assert abs(self.one['scale']-1)<1e-8
  for a in self.one['areas']:
   x,z=project(self.one,a['max_lat'],a['min_lon']);assert abs(x-a['min_x'])<1.1 and abs(z-a['min_z'])<1.1
  self.src=json.loads((work/'osm_neighborhoods.json').read_text());self.world=Saved(self.z,work/'partial');self.protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
  self.traffic,self.walk=route_points(self.z);self.roads=old.Roads(json.loads(self.z.read('osm_streets.json')),self.one)
  self.records=[];self.occupied=set();self.count=collections.Counter();self.reject=collections.Counter();self.districts=collections.Counter();self.good=set();self.plots=set()
  self.residential=[];self.names=[];self.namepts=[];self.gates=[];self.drives=[]
  for a in self.src['features']:
   t=a['tags'];p=self.points(a)
   if t.get('landuse')=='residential' and len(p)>3 and np.allclose(p[0],p[-1]):
    poly=Polygon(p)
    if poly.is_valid and poly.area>25:self.residential.append(poly)
   if t.get('service')=='driveway':
    self.drives.append(LineString(p))
   if t.get('place') and t.get('name'):
    poly=Polygon(p) if len(p)>3 and np.allclose(p[0],p[-1]) else None
    if poly is not None and poly.is_valid:self.names.append(t['name']);self.namepts.append(poly.representative_point().coords[0])
  for a in self.src['points']:
   t=a['tags'];p=project(self.one,a['lat'],a['lon'])
   if t.get('place') and t.get('name'):self.names.append(t['name']);self.namepts.append(p)
   if t.get('barrier'):self.gates.append(p)
  self.restree=STRtree(self.residential) if self.residential else None;self.nametree=cKDTree(self.namepts) if self.namepts else None
  self.gatetree=cKDTree(self.gates) if self.gates else None;self.drivetree=STRtree(self.drives) if self.drives else None
 def points(self,a):return [project(self.one,lat,lon) for lon,lat in a['coords']]
 def district(self,p):
  if self.nametree is None:return 'Unlabelled'
  d,i=self.nametree.query(p)
  return self.names[int(i)] if d<2400 else 'Unlabelled'
 def locked(self,x,z):return (x//16,z//16) in self.protected
 def get(self,x,y,z):
  try:return self.world.get(int(x),int(y),int(z))
  except ValueError:return 'missing'
 def arrival(self,p,y):
  for dx,dz in ((3,0),(0,3),(-3,0),(0,-3),(4,2),(-4,-2),(0,5),(5,0),(-5,0),(0,-5),(3,3),(-3,3)):
   x,z=cell(np.array(p)+[dx,dz]);h,b,f=self.world.surface(x,z)
   if f and b in SITE and not self.locked(x,z) and self.traffic.query([x+.5,z+.5])[0]>3.5:
    return [x+.5,h+1,z+.5]
  return None
 def add(self,source,kind,model,pos,yaw,support,evidence,ground=False,district=None):
  px,y,pz=pos;sup=[]
  cells=volumes(model,pos,yaw)
  if not cells or len(cells)>250 or cells & self.occupied:return False
  if self.locked(math.floor(px),math.floor(pz)) or any(self.locked(x,z) for x,_,z in cells):return False
  for x,h,z in support:
   b=self.get(x,h,z)
   if self.locked(x,z) or b in AIR or b in ('missing','water','lava'):return False
   sup.append([int(x),int(h),int(z),b])
  air=[]
  for x,h,z in cells:
   b=self.get(x,h,z)
   if b not in PLAIN:return False
   air.append([x,h,z,b])
  if ground:
   if self.traffic.query([px,pz])[0]<4.0 or self.walk.query([px,pz])[0]<1.6:return False
   d,*_=self.roads.nearest([px,pz])
   if d<3.6:return False
  X,Z=math.floor(px),math.floor(pz)
  for cx in range((X-3)//16,(X+3)//16+1):
   for cz in range((Z-3)//16,(Z+3)//16+1):
    for a,b,c in self.world.entity_points(cx,cz):
     if abs(a-px)<2.7 and abs(c-pz)<2.7 and abs(b-y)<2.8:
      # Reject old objects in or immediately adjacent to the rendered volume.
      if any(abs(a-(x+.5))<.86 and abs(c-(z+.5))<.86 and h-1.0<=b<=h+1.5 for x,h,z in cells):return False
  self.occupied.update(cells);district=district or self.district((px,pz))
  r={'id':len(self.records),'source_id':int(source['id']),'tags':source['tags'],'kind':kind,'model':model,'pos':list(map(float,pos)),'yaw':float(yaw),'quat':quaternion_y(yaw),'scale':[8.,8.,8.],'support_cells':sup,'air_cells':air,'evidence':evidence,'district_nearest':district,'height':float(max(b['to'][1] for b in GEO[model]['parts'])-min(b['from'][1] for b in GEO[model]['parts'])),'radius':float(max(max(abs(b['from'][0]),abs(b['to'][0]),abs(b['from'][2]),abs(b['to'][2])) for b in GEO[model]['parts']))}
  if ground or len(self.records)%12==0:
   a=self.arrival([px,pz],y)
   if a:r['arrival']=a
  self.records.append(r);self.count[kind]+=1;self.districts[district]+=1;return True
 def matched(self,poly):
  core=sample(poly.buffer(-.55),24)
  if len(core)<5:return None
  outer=sample(poly.buffer(4).difference(poly.buffer(1.0)),36)
  vals=[self.world.roof_top(x,z) for x,z in outer]
  low=[h for h,b in vals if -1610<h<-1450 and b in (SITE|ROAD)]
  if len(low)<5:return None
  g=int(np.median(low));hs=[self.world.roof_top(x,z) for x,z in core]
  highs=[h for h,b in hs if roof(b) and g+3<=h<=g+180]
  if len(highs)<.75*len(core):return None
  h=int(np.median(highs))
  if len([v for v in highs if abs(v-h)<=max(4,(h-g)*.12)])<.80*len(highs):return None
  return g,h,round(len(highs)/len(core),3)
 def groundprop(self,src,kind,model,p,yaw,allowed,evidence,dim):
  cells=old.Plan.footprint(None,p,yaw,dim);vals=[self.world.surface(x,z) for x,z in cells]
  if not vals or any(not f or b not in allowed for h,b,f in vals) or len({h for h,b,f in vals})!=1:return False
  h=vals[0][0]
  return self.add(src,kind,model,[p[0],h+1,p[1]],yaw,[(x,h,z) for x,z in cells],evidence,True)
 def dwelling(self,src,poly,ev):
  m=self.matched(poly)
  if m is None:self.reject['roof_ground_mismatch']+=1;return False
  g,h,ratio=m;self.count['matched_buildings']+=1
  t=src['tags'];id=src['id'];center=poly.centroid.coords[0];district=self.district(center);self.count['matched_'+ev]+=1
  # Candidate wall cells at the true mapped edge, never a facade guessed on blank ground.
  ring=poly.buffer(.65).difference(poly.buffer(-1.35));wallcells=sample(ring,64);inner=poly.buffer(-.30);outer=poly.buffer(.20)
  edges=[]
  for x,z in wallcells:
   if self.locked(x,z):continue
   for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
    if inner.contains(Point(x+.5+dx,z+.5+dz)) or outer.contains(Point(x+.5+dx,z+.5+dz)):continue
    if not outer.covers(Point(x+.5,z+.5)):continue
    if not inner.covers(Point(x+.5-dx,z+.5-dz)):continue
    q=np.array([x+.5+dx*.535,z+.5+dz*.535]);d=self.roads.nearest(q)[0]
    edges.append((d,x,z,dx,dz,q))
  edges.sort(key=lambda i:i[0]);edges=edges[:35]
  if not edges:return False
  before=len(self.records);nwindow=nbal=0;roof_done=False;plant=False;rib=False
  for _,x,z,dx,dz,q in edges:
   f=face([dx,dz]);tx,tz=-dz,dx
   # Two-window opening with verified solid floor and clear outward volume.
   if not nbal and (t.get('building')=='apartments' or t.get('building:use')=='apartments') and h-g>=9:
    for yy in range(g+5,min(h-1,g+26)):
     if 'glass' not in self.get(x,yy,z) or 'glass' not in self.get(x+tx,yy,z+tz):continue
     if not all(shell(self.get(a,yy-1,b)) for a,b in [(x,z),(x+tx,z+tz)]):continue
     p=q+np.array([tx,tz])*.5
     if self.add(src,'balcony','balcony_'+('iron','white','sage')[id%3],[p[0],yy-.14,p[1]],f,[(x,yy-1,z),(x+tx,yy-1,z+tz),(x,yy,z),(x+tx,yy,z+tz)],ev+'_matching_two_window_opening_inferred_decorative_balcony',district=district):nbal+=1;break
   if nwindow<2:
    for yy in range(g+2,min(h,g+18)):
     if 'glass' not in self.get(x,yy,z) or self.get(x+dx,yy,z+dz) not in PLAIN:continue
     adj=[(x-tx,yy,z-tz),(x+tx,yy,z+tz)]
     sides=[self.get(*p) for p in adj];solid=all(shell(b) for b in sides)
     if not any(shell(b) for b in sides):continue
     color=palette(next(b for b in sides if shell(b)),t,id)
     model=('shutters_' if solid and id%3==0 else 'trim_')+color
     sup=[(x,yy,z)]+[p for p,b in zip(adj,sides) if shell(b)]
     if self.add(src,'window_shutters' if model.startswith('shutters') else 'window_trim',model,[q[0],yy+.5,q[1]],f,sup,ev+'_existing_glass_opening',district=district):nwindow+=1;break
   if not roof_done:
    # Existing three-block roof-edge support and a measured lower exterior.
    th,b=self.world.roof_top(x,z);other=[self.world.roof_top(x+tx*j,z+tz*j) for j in (-1,1)]
    if th>=g+3 and roof(b) and all(yy==th and roof(bb) for yy,bb in other) and self.world.roof_top(x+dx,z+dz)[0]<=th-2:
     tile=t.get('roof:material','') in ('roof_tiles','tiles','tile','clay','terracotta') or 'terracotta' in b
     if self.add(src,'roof_eave' if tile else 'roof_cornice','tile_eave' if tile else 'flat_cornice',[q[0],th+.94,q[1]],f,[(x+tx*j,th,z+tz*j) for j in (-1,0,1)],ev+'_existing_roof_edge_style_inferred',district=district):roof_done=True
   if not plant and h-g<=14:
    for distance in (2.,3.,4.):
     p=q+np.array([dx,dz])*distance;p=np.floor(p)+.5
     if self.gatetree is not None and self.gatetree.query(p)[0]<2.2:continue
     if self.groundprop(src,'front_garden','tropical_pot_'+('ivory' if id%2 else 'terracotta'),p,f,GARDEN,ev+'_inferred_plant_on_existing_green_ground',(.74,.74)):plant=True;break
   # Opaque decorative vertical masonry only; no fake window or blocked door.
   if not rib and nwindow==0 and id%2==0:
    yy=g+3
    if all(shell(self.get(x,yy+j,z)) for j in (-1,0,1)) and all(shell(self.get(x+tx*j,yy,z+tz*j)) for j in (-1,1)):
     c=palette(self.get(x,yy,z),t,id);c=c if c in ('sage','ochre','terracotta','aqua','pink') else 'stucco'
     if self.add(src,'facade_masonry','facade_ribs_'+c,[q[0],yy+.5,q[1]],f,[(x,yy+j,z) for j in (-1,0,1)],ev+'_existing_opaque_masonry',district=district):rib=True
   if nwindow>=2 and roof_done and (plant or h-g>14) and (nbal or h-g<9 or t.get('building')!='apartments'):break
  if len(self.records)>before:
   self.good.add(id)
   for r in self.records[before:]:r.update({'match_roof_fraction':ratio,'matched_height_m':h-g,'source_area_m2':round(poly.area,1)})
   return True
  self.reject['matched_no_safe_detail']+=1;return False
 def buildings(self):
  grouped=collections.defaultdict(list)
  for a in self.src['buildings']:
   t=a['tags'];k=t.get('building:use',t.get('building'))
   if k not in RES and k!='yes':continue
   p=Polygon(self.points(a))
   if not p.is_valid or not 19<=p.area<=1800:continue
   center=p.representative_point();ev='explicit_residential'
   if k=='yes':
    if p.area>250 or self.restree is None or not len(self.restree.query(center,predicate='within')):continue
    ev='residential_landuse_inference'
   x,z=center.coords[0];grouped[math.floor(x/512),math.floor(z/512)].append((a,p,ev))
  self.count['candidate_buildings']=sum(map(len,grouped.values()));self.count['candidate_cells_512m']=len(grouped)
  # Stratified sampling: at most 85 per 512 m square, explicit tags first.
  candidates=[]
  for k,ls in sorted(grouped.items()):
   ls.sort(key=lambda r:(r[2]!='explicit_residential',hashlib.sha256(str(r[0]['id']).encode()).hexdigest()))
   candidates.extend((k,*r) for r in ls[:85])
  if len(candidates)>13000:
   by=collections.defaultdict(list)
   for k,a,p,e in candidates:by[k].append((a,p,e))
   cap=max(12,13000//len(by));candidates=[(k,*r) for k,ls in sorted(by.items()) for r in ls[:cap]]
  self.count['selected_buildings']=len(candidates);print('BUILDING CANDIDATES',dict(self.count),flush=True)
  for i,(k,a,p,ev) in enumerate(candidates):
   self.dwelling(a,p,ev)
   if i%500==0:print('BUILDINGS',i,'enhanced',len(self.good),'props',len(self.records),flush=True)
 def plots_pass(self):
  features=sorted(self.src['features'],key=lambda a:(math.floor(self.points(a)[0][0]/512),math.floor(self.points(a)[0][1]/512),a['id']))
  for a in features:
   t=a['tags'];p=self.points(a);b=t.get('barrier');kind=None
   if b not in ('wall','fence','hedge') and t.get('service')!='driveway' and t.get('leisure')!='garden':continue
   ln=LineString(p)
   if b in ('wall','fence','hedge'):
    model={'wall':'plot_wall','fence':'plot_fence','hedge':'plot_hedge'}[b];kind='mapped_plot_'+b
    for d in np.arange(2,ln.length-1,5):
     q=np.array(ln.interpolate(d).coords[0]);a0=np.array(ln.interpolate(d-1).coords[0]);a1=np.array(ln.interpolate(d+1).coords[0]);v=a1-a0
     if np.linalg.norm(v)<1:continue
     if self.gatetree is not None and self.gatetree.query(q)[0]<3:continue
     if self.drivetree is not None and len(self.drivetree.query(Point(q).buffer(2.4),predicate='intersects')):continue
     f=face([v[1],-v[0]])
     if self.groundprop(a,kind,model,q,f,GARDEN,'mapped_barrier_on_clear_existing_ground_geometry_inferred',(2.1,.60)):
      self.plots.add(a['id']);break
   elif t.get('service')=='driveway' and t.get('surface') in ('paving_stones','concrete','concrete:plates','sett','gravel') and ln.length>5:
    d=ln.length*.65;q=np.array(ln.interpolate(d).coords[0]);v=np.array(ln.interpolate(d+1).coords[0])-np.array(ln.interpolate(d-1).coords[0]);f=face(-v)
    if self.groundprop(a,'mapped_driveway','driveway_pavers',q,f,SITE,'mapped_driveway_and_explicit_surface',(1.8,2.64)):self.plots.add(a['id'])
   elif t.get('leisure')=='garden' and len(p)>3 and np.allclose(p[0],p[-1]):
    poly=Polygon(p)
    if not poly.is_valid:continue
    for x,z in sample(poly.buffer(-1),12):
     q=np.array([x+.5,z+.5])
     if self.groundprop(a,'mapped_garden','flower_trough',q,0,GARDEN,'mapped_garden_existing_green_ground_inferred_planting',(1.28,.58)):self.plots.add(a['id']);break
  # Open gateway posts only where mapped gate meets an actual mapped driveway;
  # the central passage is deliberately left free.
  for a in self.src['points']:
   if a['tags'].get('barrier')!='gate' or self.drivetree is None:continue
   p=np.array(project(self.one,a['lat'],a['lon']));ix=self.drivetree.nearest(Point(p))
   ln=self.drives[int(ix)]
   if ln.distance(Point(p))>1.8:continue
   d=ln.project(Point(p));v=np.array(ln.interpolate(min(ln.length,d+1.5)).coords[0])-np.array(ln.interpolate(max(0,d-1.5)).coords[0])
   if np.linalg.norm(v)<.8:continue
   f=face(v);post=[cell(p+rotate((u,0),f)) for u in (-1.20,1.20)]
   vals=[self.world.surface(x,z) for x,z in post];hh=vals[0][0]
   if any(not ok or b not in SITE or h!=hh for h,b,ok in vals):continue
   if self.add(a,'mapped_open_gate','open_gate_posts',[p[0],hh+1,p[1]],f,[(x,hh,z) for x,z in post],'mapped_gate_at_driveway_open_passage_inferred_posts',True):self.plots.add(a['id'])
  print('PLOTS',len(self.plots),flush=True)
 def run(self):
  self.buildings();self.plots_pass()
  assert len(self.good)>100 and len(self.records)>200,(len(self.good),len(self.records),self.count,self.reject)
  report={'provenance':self.src['provenance'],'counts':dict(self.count),'rejections':dict(self.reject),'enhanced_building_ways':len(self.good),'enhanced_plot_ways':len(self.plots),'nearest_named_neighborhood_counts':dict(self.districts),'scope':'Stratified residential sample, not all Aracaju buildings. Neighborhood names derived from nearest mapped locality, not official boundary claims.'}
  write(self.work/'planning_report.json',report);write(self.work/'neighborhood_placements.json',self.records);print('PLANNING COMPLETE',json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':Plan(Path(sys.argv[1]),Path(sys.argv[2])).run()
