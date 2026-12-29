"""Public landscape geometry matched to the exact saved Minecraft surface."""
import sys,math,json,collections,functools,zipfile,hashlib,importlib.util,random
from pathlib import Path
import numpy as np
from shapely import Polygon,Point,LineString,STRtree,contains_xy
from shapely.ops import polygonize,unary_union
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('street35_planner',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'planner.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from nbt import *
from models import models
Terrain,project,ROAD,PAVE,GRAY,GARDEN,SITE,PLAIN,PREFIX,sha,write,face,rotate,quaternion_y,route_points,cell=[getattr(old,k) for k in ('Terrain','project','ROAD','PAVE','GRAY','GARDEN','SITE','PLAIN','PREFIX','sha','write','face','rotate','quaternion_y','route_points','cell')]
BASE_SHA='08a82b4af679b9f4d6c5f99ca1778a567df1010b33de2fc580c4ea7dad8cf846'
OUT='Aracaju_Tropical_Landscape_v3.5.0.zip'
GEO=models()
GREEN={'grass_block','dirt','coarse_dirt','rooted_dirt','podzol','moss_block'}
SOIL=GREEN|{'mud','packed_mud','sand','red_sand','gravel','clay'}
COURT=SOIL|PAVE|GRAY|{'green_concrete','lime_concrete','blue_concrete','light_blue_concrete','red_concrete','orange_concrete','brown_concrete','green_terracotta','lime_terracotta','blue_terracotta','red_terracotta','orange_terracotta','brown_terracotta','green_wool','lime_wool','green_concrete_powder','light_gray_concrete','terracotta','bricks','smooth_stone'}
SPORTS={'soccer','futsal','basketball','tennis','volleyball','beachvolleyball'}
PLANTS={'short_grass','fern','azure_bluet','oxeye_daisy','dandelion','dead_bush'}
def volumes(model,pos,yaw,scale=(8.,8.,8.)):
 """Conservative per-cuboid world voxel union. Use subdivided thin sporting lines."""
 out=set();p=np.array(pos);s=np.asarray(scale)/8
 for o in GEO[model]['parts']:
  a=np.array(o['from'])*s;b=np.array(o['to'])*s;pts=[]
  for x in (a[0],b[0]):
   for z in (a[2],b[2]):
    u,v=rotate((x,z),yaw);pts.extend(([u,a[1],v],[u,b[1],v]))
  q=np.asarray(pts)+p;l=q.min(axis=0);h=q.max(axis=0)
  for X in range(math.floor(l[0]+1e-5),math.ceil(h[0]-1e-5)):
   for Y in range(math.floor(l[1]+1e-5),math.ceil(h[1]-1e-5)):
    for Z in range(math.floor(l[2]+1e-5),math.ceil(h[2]-1e-5)):out.add((X,Y,Z))
 return out
class Saved(Terrain):
 @functools.lru_cache(maxsize=350000)
 def roof_top(self,x,z):
  try:
   c=self.chunk(x//16,z//16);key=x//16,z//16
   if key not in self.hm:self.hm[key]=unpack_longs(get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE'),12,256).reshape(16,16)+int(get(c.d,'yPos',-127))*16-1
   y=int(self.hm[key][z%16,x%16]);b=c.get(x,y,z)
   return c.top(x,z) if b in AIR else (y,b)
  except (ValueError,TypeError,FileNotFoundError):return -9999,'air'
def sourcegeom(a,one):
 def coords(ls):return [project(one,lat,lon) for lon,lat in ls]
 if a['type']=='way':
  p=coords(a.get('coords',[]))
  if len(p)<2:return None
  if len(p)>3 and np.allclose(p[0],p[-1]):
   q=Polygon(p)
   return q if q.is_valid else None
  return LineString(p)
 if a['type']=='relation':
  outer=[];inner=[]
  for m in a.get('members',[]):
   cs=coords(m.get('coords',[]))
   if len(cs)>1:(inner if m['role']=='inner' else outer).append(LineString(cs))
  if not outer:return None
  polys=list(polygonize(unary_union(outer)))
  if not polys:return None
  poly=unary_union(polys)
  if inner:
   inn=list(polygonize(unary_union(inner)))
   if inn:poly=poly.difference(unary_union(inn))
  return poly if poly.is_valid and not poly.is_empty else None
 return None
def sample_area(poly,step,cap,seed):
 """Spatially stratified random jitter with a deterministic seed and bounded work."""
 if poly.is_empty:return []
 x0,z0,x1,z1=poly.bounds;A=poly.area
 step=max(step,math.sqrt(max(A,1)/(max(1,cap)*1.8)))
 # Limit grid cells even for complex large multipolygons or thin ribbons.
 step=max(step,math.sqrt((x1-x0)*(z1-z0)/12000))
 rng=np.random.default_rng(seed%2**32);x=np.arange(x0,x1,step);z=np.arange(z0,z1,step)
 if not len(x) or not len(z):return []
 xx,zz=np.meshgrid(x,z);xx=xx+rng.uniform(.15,.85,xx.shape)*step;zz=zz+rng.uniform(.15,.85,zz.shape)*step
 pp=np.column_stack((xx.ravel(),zz.ravel()));pp=pp[contains_xy(poly,pp[:,0],pp[:,1])]
 if not len(pp):
  p=poly.representative_point()
  return [np.floor(p.coords[0])+.5] if poly.area>4 else []
 if len(pp)>cap:pp=pp[rng.choice(len(pp),cap,replace=False)]
 return [np.floor(p)+.5 for p in pp]
def shape(poly):
 q=poly.minimum_rotated_rectangle
 if q.geom_type!='Polygon' or q.area<=0 or poly.area/q.area<.76:return None
 a=np.array(q.exterior.coords[:4]);edges=np.roll(a,-1,axis=0)-a;L=np.linalg.norm(edges,axis=1);i=int(np.argmax(L));long=edges[i]/L[i];wide=np.array([long[1],-long[0]])
 return np.mean(a,axis=0),wide,long,float(min(L)),float(max(L))
class Plan:
 def __init__(self,base,work):
  assert sha(base)==BASE_SHA
  self.z=zipfile.ZipFile(base);self.work=work;self.one=json.loads(self.z.read(PREFIX+'arnis_one_world.json'));assert abs(self.one['scale']-1)<1e-8
  for a in self.one['areas']:
   x,z=project(self.one,a['max_lat'],a['min_lon']);assert abs(x-a['min_x'])<1.1 and abs(z-a['min_z'])<1.1
  self.src=json.loads((work/'osm_landscape.json').read_text());self.world=Saved(self.z,work/'partial');self.protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
  self.traffic,self.walk=route_points(self.z);self.roads=old.Roads(json.loads(self.z.read('osm_streets.json')),self.one)
  self.records=[];self.plantings=[];self.occupied=set();self.count=collections.Counter();self.reject=collections.Counter();self.sites=collections.defaultdict(set);self.site_names=set();self.features=[];self.paths=[];self.exclusion=[];self.nature_objects=collections.defaultdict(list);self.sport_areas=[];self.water_areas=[]
  for a in self.src['features']:
   q=sourcegeom(a,self.one)
   if q is None or q.is_empty:continue
   t=a['tags']
   if t.get('highway') or t.get('man_made') in ('pier','boardwalk'):
    if q.geom_type=='Polygon':q=q.boundary
    if q.length>1:self.paths.append(q)
    continue
   if q.geom_type not in ('Polygon','MultiPolygon'):continue
   if q.area<4:continue
   self.features.append((a,q))
   if t.get('leisure') in ('pitch','swimming_pool','track','playground','stadium','fitness_station'):self.exclusion.append(q)
   if t.get('leisure') in ('pitch','swimming_pool','track','stadium'):self.sport_areas.append(q)
   if t.get('natural')=='water' or t.get('waterway')=='riverbank':self.water_areas.append(q)
  self.path_tree=STRtree(self.paths) if self.paths else None
  self.exclusion_tree=STRtree(self.exclusion) if self.exclusion else None
  self.sport_tree=STRtree(self.sport_areas) if self.sport_areas else None
  self.water_tree=STRtree(self.water_areas) if self.water_areas else None
 def locked(self,x,z):return (x//16,z//16) in self.protected
 def get(self,x,y,z):
  try:return self.world.get(int(x),int(y),int(z))
  except ValueError:return 'missing'
 def near(self,tree,p,r):
  return tree is not None and len(tree.query(Point(p).buffer(r),predicate='intersects'))>0
 def road_safe(self,p,r=0,path=True):
  if self.traffic.query(p)[0]<r+4.0 or self.walk.query(p)[0]<r+1.4:return False
  if self.roads.nearest(p)[0]<r+3.4:return False
  if path and self.near(self.path_tree,p,r+1.25):return False
  return True
 def old_clear(self,cells,r=1.5):
  # Check every old entity position against the occupied volume plus margin.
  if not cells:return False
  xs=[c[0] for c in cells];ys=[c[1] for c in cells];zs=[c[2] for c in cells];x0,x1=min(xs),max(xs);z0,z1=min(zs),max(zs);y0,y1=min(ys),max(ys)
  for cx in range(math.floor((x0-r)/16),math.floor((x1+r)/16)+1):
   for cz in range(math.floor((z0-r)/16),math.floor((z1+r)/16)+1):
    for x,y,z in self.world.entity_points(cx,cz):
     if x0-r<=x<=x1+1+r and z0-r<=z<=z1+1+r and y0-2<=y<=y1+2:
      for X in range(math.floor(x-r),math.floor(x+r)+1):
       for Z in range(math.floor(z-r),math.floor(z+r)+1):
        for Y in range(math.floor(y-2),math.floor(y+2)+1):
         if (X,Y,Z) in cells:return False
  return True
 def arrival(self,p):
  for r in (3,5,8,12,16,24):
   for a in range(8):
    q=np.array(p)+r*np.array([math.cos(a*math.tau/8),math.sin(a*math.tau/8)]);x,z=cell(q);h,b,f=self.world.surface(x,z)
    if f and b in SITE and not self.locked(x,z) and (x,h+1,z) not in self.occupied and self.traffic.query([x+.5,z+.5])[0]>4 and self.get(x,h+1,z) in PLAIN and self.get(x,h+2,z) in PLAIN:return [x+.5,h+1,z+.5]
  return None
 def register(self,a,kind):
  self.sites[kind].add((a['type'],a['id']))
  if a['tags'].get('name'):self.site_names.add(a['tags']['name'])
 def add(self,a,kind,model,pos,yaw,support,evidence,scale=(8.,8.,8.),allow_water=False,overlap=None,arrival=True):
  cells=volumes(model,pos,yaw,scale);px,y,pz=pos
  if not cells or len(cells)>3500 or any(c in self.occupied and c not in (overlap or ()) for c in cells):return False
  if self.locked(math.floor(px),math.floor(pz)) or any(self.locked(x,z) for x,_,z in cells):return False
  sup=[]
  for x,h,z in support:
   b=self.get(x,h,z)
   if self.locked(x,z) or b in AIR|{'missing','water','lava'}:return False
   sup.append([int(x),int(h),int(z),b])
  air=[]
  for x,h,z in cells:
   b=self.get(x,h,z)
   if b not in PLAIN and not(allow_water and h<y and b=='water'):return False
   air.append([x,h,z,b])
  if not self.old_clear(cells,1.3):return False
  self.occupied.update(cells);s=np.asarray(scale)/8;radius=max(max(abs(b['from'][0]*s[0]),abs(b['to'][0]*s[0]),abs(b['from'][2]*s[2]),abs(b['to'][2]*s[2])) for b in GEO[model]['parts'])
  r={'id':len(self.records),'source_id':int(a['id']),'source_type':a['type'],'tags':a['tags'],'kind':kind,'model':model,'pos':list(map(float,pos)),'yaw':float(yaw),'quat':quaternion_y(yaw),'scale':list(map(float,scale)),'support_cells':sup,'air_cells':air,'evidence':evidence,'site_name':a['tags'].get('name',''),'height':float(max(b['to'][1] for b in GEO[model]['parts'])*s[1]-min(b['from'][1] for b in GEO[model]['parts'])*s[1]),'radius':float(radius),'allow_water':allow_water}
  if arrival and (len(self.records)%4==0 or a['tags'].get('name')):
   p=self.arrival([px,pz])
   if p:r['arrival']=p
  self.records.append(r);self.count[kind]+=1;self.register(a,kind);return True
 def ground(self,a,q,kind,model,p,yaw,allowed,evidence,dim,radius,exclude=True):
  if len(self.records)>=4900:return False
  if not q.covers(Point(p).buffer(radius)) or (exclude and self.near(self.exclusion_tree,p,radius+.8)):return False
  if not self.road_safe(p,radius,True):return False
  xy=old.Plan.footprint(None,p,yaw,dim);vals=[self.world.surface(x,z) for x,z in xy]
  if not vals or any(not f or b not in allowed for h,b,f in vals) or len({h for h,b,f in vals})!=1:return False
  h=vals[0][0]
  return self.add(a,kind,model,[p[0],h+1,p[1]],yaw,[(x,h,z) for x,z in xy],evidence)
 def spread_ok(self,p,spacing):
  k=tuple(np.floor(np.asarray(p)/12).astype(int))
  return all(math.dist(p,x)>spacing for i in range(k[0]-2,k[0]+3) for j in range(k[1]-2,k[1]+3) for x in self.nature_objects[i,j])
 def mark_spread(self,p):self.nature_objects[tuple(np.floor(np.asarray(p)/12).astype(int))].append(tuple(p))
 def plant(self,a,q,p,kind,rng):
  if len(self.plantings)>=16000:return False
  x,z=cell(p);y,b,f=self.world.surface(x,z)
  if not f or b not in GREEN|{'sand','red_sand'} or self.locked(x,z) or not q.covers(Point(x+.5,z+.5)) or (x,y+1,z) in self.occupied or self.near(self.exclusion_tree,p,1.) or not self.road_safe(p,.3,True):return False
  if not self.old_clear({(x,y+1,z)},2.):return False
  original=self.get(x,y+1,z)
  if original not in ('air','cave_air') or (y+1)//16 not in self.world.chunk(x//16,z//16).sections:return False
  if b in ('sand','red_sand'):
   if kind not in ('coastal_scrub','shore_vegetation'):return False
   n='dead_bush'
  elif kind=='park_planting':n=rng.choice(['short_grass','short_grass','fern','fern','azure_bluet','oxeye_daisy','dandelion'])
  else:n=rng.choice(['short_grass','short_grass','short_grass','fern','fern'])
  self.plantings.append({'source_id':int(a['id']),'source_type':a['type'],'site_name':a['tags'].get('name',''),'tags':a['tags'],'kind':kind,'x':int(x),'y':int(y+1),'z':int(z),'old':original,'new':n,'support':b,'evidence':'mapped_habitat_existing_clear_suitable_soil_inferred_vanilla_plant'})
  self.occupied.add((x,y+1,z));self.count['plant_'+n]+=1;self.register(a,'real_plant_'+kind);return True
 def sport_surface(self,x,z):
  h,b=self.world.roof_top(x,z)
  colored=b.endswith(('_concrete','_concrete_powder','_terracotta','_wool'))
  ok=-1610<h<-1450 and (b in COURT or colored) and self.get(x,h-1,z) not in AIR|{'missing','water','lava'} and self.get(x,h+1,z) in PLAIN and self.get(x,h+2,z) in PLAIN
  return h,b,ok
 def sports(self):
  fs=[(a,q) for a,q in self.features if a['tags'].get('leisure')=='pitch']
  fs.sort(key=lambda t:(not bool(t[0]['tags'].get('name')), t[0]['id']))
  for a,q in fs:
   t=a['tags'];sport=t.get('sport','')
   if sport not in SPORTS or t.get('access') in ('private','no','customers') or t.get('covered')=='yes' or t.get('location')=='indoor':self.reject['pitch_unclassified_or_private']+=1;continue
   D=shape(q)
   if D is None:self.reject['pitch_nonrectangular']+=1;continue
   center,wide,long,W,L=D
   if not (8<=W<=85 and 12<=L<=125 and 1.12<=L/W<=3.2):self.reject['pitch_dimensions']+=1;continue
   width=W-1.6;length=L-(4.8 if sport in ('soccer','futsal','basketball') else 1.5)
   if width<6 or length<10:continue
   if sport in ('volleyball','beachvolleyball') and not 1.4<length/width<2.8:continue
   if sport=='tennis' and not 1.6<length/width<3.1:continue
   if sport=='basketball' and not 1.3<length/width<2.5:continue
   yaw=face(-long);samples=[]
   for i in np.linspace(-.46,.46,7):
    for j in np.linspace(-.46,.46,11):
     p=center+wide*width*i+long*length*j;X,Z=cell(p);samples.append((X,Z,self.sport_surface(X,Z)))
   hs=[h for _,_,(h,b,f) in samples if f]
   if len(hs)<.82*len(samples):self.reject['pitch_surface_coverage']+=1;continue
   h=int(np.median(hs))
   if sum(abs(yy-h)<=2 for yy in hs)<.90*len(samples):self.reject['pitch_height_variation']+=1;continue
   # Compare with exposed ground near the outline, excluding roof-top courts.
   ring=[]
   for i in (-.6,.6):
    for j in (-.4,0,.4):
     for p in (center+wide*W*i+long*L*j,center+wide*W*j+long*L*i):
      X,Z=cell(p);gy,b,ok=self.sport_surface(X,Z)
      if ok:ring.append(gy)
   if len(ring)<3 or abs(h-np.median(ring))>3:self.reject['pitch_ground_reference']+=1;continue
   if any(self.locked(x,z) for x,z,_ in samples) or not self.road_safe(center,0,False):self.reject['pitch_protected_or_route']+=1;continue
   self.count['surface_matched_sports_sites']+=1
   pos=[center[0],h+1.015,center[1]];scale=[8*width,8,8*length];model='lines_'+sport;cells=volumes(model,pos,yaw,scale)
   support=sorted({(x,h,z) for x,_,z in cells});sv=[self.sport_surface(x,z) for x,_,z in support]
   pp=np.array([[x+.5,z+.5] for x,_,z in support])
   # Full court lines only on uniform actual surface. Leave already marked fields alone.
   existing_marks=sum(b in ('white_concrete','yellow_concrete','white_wool','white_concrete_powder') for _,b,_ in sv)
   court_cells=set()
   if existing_marks>=max(4,len(sv)*.025):self.reject['pitch_existing_markings_preserved']+=1
   elif any(not q.buffer(.5).covers(Point(x+.5,z+.5)) for x,_,z in cells):self.reject['pitch_boundary']+=1
   elif any(not f or yy!=h for yy,b,f in sv):self.reject['pitch_marking_clearance']+=1
   elif min(self.traffic.query(pp)[0])<4 or min(self.walk.query(pp)[0])<1.4:self.reject['pitch_route_conflict']+=1
   elif self.add(a,'court_'+sport,model,pos,yaw,support,'mapped_sport_rectangular_footprint_existing_flat_surface_inferred_line_layout',scale):
    self.records[-1].update({'playing_width_m':round(width,2),'playing_length_m':round(length,2),'source_area_m2':round(q.area,2)})
    self.count['matched_courts']+=1;court_cells=set(cells)
   else:self.reject['pitch_display_no_fit']+=1
   # Equipment may fit real ground at the ends even if the full surface is slightly uneven
   # or the original court already has painted lines. Each end must have its own uniform support.
   pairs=[]
   if sport in ('soccer','futsal'):
    goal_name='goal_full' if sport=='soccer' and width>45 and length>75 else 'goal_small' if sport=='soccer' and width>15 else 'goal_futsal'
    for k in (-1,1):
     p=center+long*(k*length/2);pairs.append((goal_name,p,yaw+(180 if k<0 else 0),(8.,8.,8.),k))
   elif sport=='basketball':
    for k in (-1,1):
     p=center+long*(k*length/2);pairs.append(('basket_hoop',p,yaw+(180 if k<0 else 0),(8.,8.,8.),k))
   elif sport in ('tennis','volleyball','beachvolleyball'):
    pairs.append(('tennis_net' if sport=='tennis' else 'beachvolley_net' if sport=='beachvolleyball' else 'volleyball_net',center,yaw,(8*width,8.,8.),0))
   begin=len(self.records);added=[]
   for model,orig,f,sc,k in pairs:
    found=False
    for shift in (0.,.5,1.0,1.5):
     p=orig-long*k*shift;X,Z=cell(p);g,b,ok=self.sport_surface(X,Z)
     if not ok or abs(g-h)>2:continue
     pp=[p[0],g+1.01,p[1]];cc=volumes(model,pp,f,sc);ss=sorted({(x,g,z) for x,Y,z in cc if Y==g+1})
     if not ss or any(not q.buffer(.45).covers(Point(x+.5,z+.5)) or self.sport_surface(x,z)[0]!=g or not self.sport_surface(x,z)[2] for x,_,z in ss):continue
     ar=np.array([[x+.5,z+.5] for x,_,z in ss])
     if min(self.traffic.query(ar)[0])<4 or min(self.walk.query(ar)[0])<1.4:continue
     if self.add(a,'sport_equipment_'+model,model,pp,f,ss,'mapped_surface_matched_pitch_equipment_style_inferred',sc,overlap=court_cells,arrival=False):
      self.records[-1].update({'playing_width_m':round(width,2),'playing_length_m':round(length,2),'source_area_m2':round(q.area,2),'goal_or_net_inset_m':shift});added.append(cc);found=True;break
    if not found:break
   if len(added)!=len(pairs):
    for r in self.records[begin:]:self.count[r['kind']]-=1;self.sites[r['kind']].discard((a['type'],a['id']))
    self.records=self.records[:begin]
    for cc in added:self.occupied.difference_update(cc-court_cells)
    self.reject['paired_equipment_no_fit']+=1
   elif added:
    self.count['sports_sites_with_equipment']+=1
    r=self.records[begin];visit=self.arrival([r['pos'][0],r['pos'][2]])
    if visit:r['arrival']=visit
  print('SPORTS',dict(self.count),dict(self.reject),flush=True)
 def mangrove(self,a,q,p,yaw):
  if not q.covers(Point(p).buffer(1.7)) or not self.road_safe(p,2.1,True) or self.near(self.exclusion_tree,p,2.5):return False
  x,z=cell(p);h,b=self.world.roof_top(x,z)
  if b=='water':
   # A stilt-root model only on mapped mangrove wetland with actual shallow water and solid bed.
   xy=old.Plan.footprint(None,p,yaw,(2.3,2.3));supports=[]
   for X,Z in xy:
    y,v=self.world.roof_top(X,Z)
    if y!=h or v!='water' or not -1610<y<-1450:return False
    bed=None
    for depth in (1,2):
     k=self.get(X,y-depth,Z)
     if k in SOIL|{'stone','sandstone'}:bed=y-depth;break
     if k!='water':break
    if bed is None:return False
    supports.append((X,bed,Z))
   # Roots extend into existing surface water; its block state is preserved.
   return self.add(a,'mangrove_shallows','mangrove_shallows',[p[0],h+1.,p[1]],yaw,supports,'mapped_wetland_mangrove_existing_shallow_water_and_bed_inferred_tree',allow_water=True)
  return self.ground(a,q,'mangrove_bank','mangrove_bank',p,yaw,SOIL,'mapped_wetland_mangrove_existing_ground_inferred_tree',(.42,.42),1.8)
 def landscape(self):
  fs=[]
  for a,q in self.features:
   t=a['tags'];k=t.get('leisure');n=t.get('natural');lu=t.get('landuse')
   if t.get('access') in ('private','no','customers'):continue
   if k in ('park','garden') or lu in ('recreation_ground','village_green'):typ='park'
   elif n=='wetland':typ='mangrove' if t.get('wetland')=='mangrove' else 'wetland'
   elif n in ('wood',) or lu=='forest':typ='wood'
   elif n in ('scrub','sand','beach','heath'):typ='scrub'
   elif n in ('grassland',) or lu in ('grass','meadow'):typ='grass'
   else:continue
   p=q.representative_point();fs.append((a,q,typ,tuple(np.floor(np.array(p.coords[0])/512).astype(int))))
  # Named parks first, then geographic sectors to spread planting across the whole city.
  fs.sort(key=lambda f:(f[2]!='park',not bool(f[0]['tags'].get('name')),f[3],f[0]['id']))
  for i,(a,q,typ,_) in enumerate(fs):
   if len(self.records)>4800 and len(self.plantings)>15000:break
   id=a['id'];rng=random.Random(str(id));inner=q.buffer(-1.6)
   if inner.is_empty:continue
   step={'park':13,'mangrove':19,'wetland':21,'wood':21,'scrub':15,'grass':17}[typ]
   cap={'park':25,'mangrove':65,'wetland':24,'wood':35,'scrub':4,'grass':10}[typ]
   pts=sample_area(inner,step,cap,id)
   for p in pts:
    if self.near(self.exclusion_tree,p,2.1) or not self.spread_ok(p,5.0 if typ=='park' else 8.0):continue
    yaw=rng.choice([0,45,90,135,180,225,270,315]);ok=False
    if typ=='mangrove':
     if len(self.records)<4800:ok=self.mangrove(a,q,p,yaw)
    elif typ=='wetland':
     ok=self.ground(a,q,'wetland_sedge','sedge_clump',p,yaw,SOIL,'mapped_wetland_existing_bank_inferred_sedge',(.5,.5),.72)
    elif typ=='wood':
     model=rng.choice(['park_canopy','coastal_canopy','fern_clump']);rad=2.1 if 'canopy' in model else .85
     ok=self.ground(a,q,'woodland_vegetation',model,p,yaw,GREEN,'mapped_woodland_existing_clear_soil_inferred_tropical_plant',(.48,.48),rad)
    elif typ=='scrub':
     model=rng.choice(['coastal_scrub','restinga_grass','bromeliad']);rad=.9 if model=='coastal_scrub' else .65
     ok=self.ground(a,q,'coastal_vegetation',model,p,yaw,SOIL,'mapped_scrub_beach_or_sand_existing_soil_inferred_restinga_planting',(.46,.46),rad)
    elif typ=='park':
     model=rng.choice(['park_canopy','coconut_palm','young_palm','flowering_shrub','tropical_shrub','bromeliad','fern_clump','flowering_shrub']);rad=2.2 if ('canopy' in model or 'palm' in model) else .95
     ok=self.ground(a,q,'park_vegetation',model,p,yaw,GREEN,'mapped_park_garden_existing_clear_soil_inferred_tropical_vegetation',(.5,.5),rad)
    elif typ=='grass':
     model=rng.choice(['fern_clump','tropical_shrub','restinga_grass']);ok=self.ground(a,q,'green_space_vegetation',model,p,yaw,GREEN,'mapped_grass_green_space_existing_soil_inferred_plant',(.46,.46),.85)
    if ok:self.mark_spread(p)
    # A patch of actual survival, non-colliding Minecraft ground plants around the checked location.
    if typ!='mangrove':
     for _ in range(3 if typ=='scrub' else 5):
      x,z=np.floor(p+np.array([rng.uniform(-3.3,3.3),rng.uniform(-3.3,3.3)]))+.5
      self.plant(a,q,[x,z],'park_planting' if typ=='park' else 'coastal_scrub' if typ=='scrub' else 'habitat_planting',rng)
   if i%500==0:print('HABITATS',i,'displays',len(self.records),'plants',len(self.plantings),flush=True)
 def shoreline(self):
  # Border only mapped inland water / lagoons, never alter water depth or banks.
  fs=[(a,q) for a,q in self.features if a['tags'].get('natural')=='water' and a['tags'].get('water') not in ('river','sea','ocean','reservoir') and 200<=q.area<=3000000]
  fs.sort(key=lambda f:(not bool(f[0]['tags'].get('name')),f[0]['id']))
  for a,q in fs:
   if len(self.records)>5200:break
   line=q.boundary
   if line.geom_type!='LineString':continue
   rng=random.Random(a['id']);inside=q.buffer(-.5);band=q.buffer(5).difference(q.buffer(.35))
   for d in np.arange(6,line.length,min(30,max(13,line.length/30)))[:60]:
    p=np.array(line.interpolate(d).coords[0]);a0=np.array(line.interpolate(max(0,d-1)).coords[0]);a1=np.array(line.interpolate(min(line.length,d+1)).coords[0]);v=a1-a0;norm=np.linalg.norm(v)
    if norm<.1:continue
    v=np.array([-v[1],v[0]])/norm
    for sign in (-1,1):
     r=np.floor(p+v*sign*2.7)+.5
     if not band.covers(Point(r)) or not self.spread_ok(r,8.):continue
     # Verify actual saved water within the mapped bank on the other side.
     w=np.floor(p-v*sign*1.6).astype(int)
     if not inside.covers(Point(w+.5)) or self.world.roof_top(*w)[1]!='water':continue
     if self.ground(a,band,'lagoon_bank','sedge_clump',r,face(v*sign),SOIL,'mapped_inland_water_existing_water_and_bank_inferred_reeds',(.44,.44),.75):
      self.mark_spread(r)
      for j in (-1,1):self.plant(a,band,np.floor(r+(a1-a0)/norm*j*1.5)+.5,'shore_vegetation',rng)
      break
 def playgrounds(self):
  for a,q in self.features:
   t=a['tags'];typ=t.get('leisure')
   if typ not in ('playground','fitness_station') or t.get('access') in ('private','no','customers') or t.get('covered')=='yes' or q.area<24:continue
   # Sparse equipment only within explicitly mapped areas; original designs, not exact surveyed layouts.
   for i,p in enumerate(sample_area(q.buffer(-2),6,4,a['id'])):
    model='fitness_pullup' if typ=='fitness_station' else 'play_swing' if i%2==0 else 'play_slide'
    if self.near(self.sport_tree,p,2):continue
    if self.ground(a,q,'mapped_'+typ,model,p,0,SOIL|SITE,'mapped_recreation_area_existing_open_ground_inferred_equipment',(2.2,.9) if model=='play_swing' else (.7,1.6) if model=='play_slide' else (1.7,.4),1.4,False):break
 def outdoor_points(self):
  # Avoid repeating v3.3 mapped street trees/benches; explicit picnic sites are distinct.
  for a in self.src['points']:
   t=a['tags'];typ=t.get('tourism');p=np.array(project(self.one,a['lat'],a['lon']))
   if typ!='picnic_site' or t.get('access') in ('private','no','customers'):continue
   q=Point(p).buffer(3.2)
   for delta in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
    r=np.floor(p+delta)+.5
    if self.ground(a,q,'mapped_picnic','picnic_table',r,0,SOIL|SITE,'mapped_picnic_site_inferred_table_existing_open_ground',(1.9,1.55),1.25):break
 def replan_sports(self):
  oldreport=json.loads((self.work/'planning_report.json').read_text())
  self.records=[r for r in json.loads((self.work/'landscape_placements.json').read_text()) if not r['kind'].startswith(('court_','sport_equipment_'))]
  self.plantings=json.loads((self.work/'landscape_plantings.json').read_text())
  for i,r in enumerate(self.records):
   r['id']=i;self.occupied.update(tuple(p[:3]) for p in r['air_cells']);self.count[r['kind']]+=1;self.sites[r['kind']].add((r['source_type'],r['source_id']))
   if r['site_name']:self.site_names.add(r['site_name'])
  for r in self.plantings:
   self.occupied.add((r['x'],r['y'],r['z']));self.count['plant_'+r['new']]+=1;self.sites['real_plant_'+r['kind']].add((r['source_type'],r['source_id']))
   if r['site_name']:self.site_names.add(r['site_name'])
  self.sports();self.finish()
 def run(self):
  self.sports();self.playgrounds();self.outdoor_points();self.landscape();self.shoreline();self.finish()
 def finish(self):
  assert len(self.records)>150 and len(self.plantings)>300,(len(self.records),len(self.plantings),self.count,self.reject)
  report={'provenance':self.src['provenance'],'counts':dict(self.count),'rejections':dict(self.reject),'source_sites_by_category':{k:len(v) for k,v in self.sites.items()},'distinct_source_sites':len(set().union(*self.sites.values())),'named_sites':sorted(self.site_names),'scope':'Original landscape models and vanilla plants selected from actual mapped public geometry, not surveyed species or exact sports equipment. All existing water and non-air blocks retained.'}
  write(self.work/'planning_report.json',report);write(self.work/'landscape_placements.json',self.records);write(self.work/'landscape_plantings.json',self.plantings);print('LANDSCAPE PLANNING COMPLETE',json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':
 p=Plan(Path(sys.argv[1]),Path(sys.argv[2]));p.replan_sports() if len(sys.argv)>3 and sys.argv[3]=='checkpoint-sports' else p.run()
