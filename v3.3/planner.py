"""Conservative source-to-voxel streetscape matching. No terrain editing."""
import sys,math,collections,json,re,functools,csv,hashlib,zipfile
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from shapely import Polygon,Point,LineString,contains_xy
P=Path(__file__).resolve().parent
import importlib.util
path=P.parent/('v3.1' if (P.parent/'v3.1').exists() else 'v31')/'planner.py'
spec=importlib.util.spec_from_file_location('street31',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
Terrain,project,ROAD,PAVE,FOUND,PREFIX=(getattr(module,k) for k in ('Terrain','project','ROAD','PAVE','FOUND','PREFIX'))
from nbt import *
GRAY={'gray_concrete','gray_terracotta','cyan_terracotta','gray_concrete_powder'}
GARDEN={'grass_block','dirt','coarse_dirt','sand','red_sand','gravel','podzol','rooted_dirt','moss_block'}
SITE=(PAVE|GARDEN)-GRAY-{'white_concrete','yellow_concrete'}
PLAIN=AIR-{'light'}
BASE_SHA='251e4fecf298b1b1723bfa9f66d3a0244e114e6d3b29e8e2edf283f0464214b6'
OUT='Aracaju_Real_Streetscape_v3.3.0.zip'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist() if isinstance(x,np.ndarray) else (_ for _ in ()).throw(TypeError(type(x).__name__)))+'\n')
def unit(a):
 a=np.asarray(a,dtype=float);n=np.linalg.norm(a);return a/n if n>1e-8 else np.array([0.,1.])
def face(v):return math.degrees(math.atan2(-float(v[0]),-float(v[1])))
def rotate(p,theta):
 c,s=math.cos(math.radians(theta)),math.sin(math.radians(theta))
 return np.array([c*p[0]+s*p[1],-s*p[0]+c*p[1]])
def quaternion_y(theta):q=math.radians(theta)/2;return [0.,math.sin(q),0.,math.cos(q)]
def align_z(v):
 v=np.asarray(v,dtype=float);v/=np.linalg.norm(v);q=np.array([-v[1],v[0],0.,1+v[2]]);n=np.linalg.norm(q)
 return (q/n).tolist() if n>1e-8 else [0.,1.,0.,0.]
def cell(p):return tuple(np.floor(p).astype(int))
def point_rows(poly,step=3):
 L=poly.length
 return [np.array(poly.interpolate(i).coords[0]) for i in np.arange(step/2,L,step)]
def line_samples(a,b,step=1):
 return np.linspace(a,b,max(2,math.ceil(math.dist(a,b)/step)+1))
class Roads:
 def __init__(self,src,one):
  self.segs=[];self.nodes={};self.neigh=collections.defaultdict(set);self.at=collections.defaultdict(list);points=[];index=[]
  for w in src['ways']:
   t=w['tags']
   if t.get('bridge') not in (None,'no') or t.get('tunnel') not in (None,'no'):continue
   p=[np.array(project(one,lat,lon)) for lon,lat in w['coords']]
   for i,n in enumerate(w['nodes']):self.nodes[n]=p[i]
   for i,(a,b) in enumerate(zip(p,p[1:])):
    L=math.dist(a,b)
    if L<.2:continue
    u=unit(b-a);j=len(self.segs);self.segs.append((a,b,u,w));ids=w['nodes']
    self.neigh[ids[i]].add(ids[i+1]);self.neigh[ids[i+1]].add(ids[i])
    self.at[ids[i]].append((j,1));self.at[ids[i+1]].append((j,-1))
    for q in line_samples(a,b,5):points.append(q);index.append(j)
  self.idx=np.array(index);self.tree=cKDTree(points)
 def nearest(self,p):
  ds,ix=self.tree.query(p,k=min(10,len(self.idx)))
  best=None
  for j in set(self.idx[np.atleast_1d(ix)]):
   a,b,u,w=self.segs[j];q=a+np.clip(np.dot(np.array(p)-a,u),0,math.dist(a,b))*u;d=math.dist(p,q)
   if best is None or d<best[0]:best=(d,q,u,w)
  return best
def route_points(z):
 paths=[];walk=[]
 for n in ('Traffic_routes.json','City_life_walk_routes.json'):
  for r in json.loads(z.read(n)):
   (walk if 'walk' in n else paths).extend([[f['x'],f['z']] for f in r['frames']])
 for r in json.loads(z.read('Coast_life_plan.json'))['routes']:paths.extend([[f['x'],f['z']] for f in r['frames']])
 l=json.loads(z.read('Living_city_plan.json'))
 for r in l['routes']:paths.extend([[f['x'],f['z']] for f in r['frames']])
 for r in l['walkers']:walk.extend([[f['x'],f['z']] for f in r['frames']])
 for s in json.loads(z.read('City_life_plan.json'))['signals']:walk.extend(np.linspace(s['walk_start'],s['walk_end'],30).tolist())
 return cKDTree(paths),cKDTree(walk)
class Plan:
 def __init__(self,base,work):
  assert sha(base)==BASE_SHA
  self.z=zipfile.ZipFile(base);self.work=work;self.one=json.loads(self.z.read(PREFIX+'arnis_one_world.json'));assert abs(self.one['scale']-1)<1e-8
  for a in self.one['areas']:
   x,z=project(self.one,a['max_lat'],a['min_lon']);assert abs(x-a['min_x'])<1.1 and abs(z-a['min_z'])<1.1
  self.source=json.loads((work/'osm_streetscape.json').read_text());self.street=json.loads(self.z.read('osm_streets.json'));self.roads=Roads(self.street,self.one)
  self.world=Terrain(self.z,work/'partial');self.protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
  self.traffic,self.walk=route_points(self.z);self.records=[];self.marked=set();self.objects=collections.defaultdict(list);self.stats=collections.Counter();self.reject=collections.Counter();self.lamps=[];self.poles={};self.audit=[]
 def xy(self,n):return np.array(project(self.one,n['lat'],n['lon']))
 def locked(self,x,z):return (x//16,z//16) in self.protected
 def ground(self,p):
  a,b=cell(p);return self.world.surface(a,b)
 def road(self,p,maxdist=12):
  d,q,u,w=self.roads.nearest(p)
  if d>maxdist:return None
  for offset in (0,-1.,1.,-2.,2.):
   c=q+np.array([-u[1],u[0]])*offset
   h,b,f=self.ground(c)
   if f and b in GRAY:return c,u,h,w
  return None
 def old_clear(self,p,y,r,h=3):
  x,z=np.floor(p).astype(int);r2=r+1.35
  for cx in range(math.floor((x-r2)/16),math.floor((x+r2)/16)+1):
   for cz in range(math.floor((z-r2)/16),math.floor((z+r2)/16)+1):
    for a,b,c in self.world.entity_points(cx,cz):
     if y-1.0<=b<=y+h and math.hypot(a-p[0],c-p[1])<r2:return False
  return True
 def new_clear(self,p,y,r,h):
  c=np.floor(np.array(p)/8).astype(int)
  for a in range(c[0]-2,c[0]+3):
   for b in range(c[1]-2,c[1]+3):
    for q,yy,rr,hh in self.objects[a,b]:
     if y<yy+hh+1 and yy<y+h+1 and math.dist(q,p)<r+rr+.45:return False
  return True
 def footprint(self,p,angle,dim):
  # Sample the entire oriented rectangular footprint including actual corners.
  w,l=dim
  return {cell(np.asarray(p)+rotate((a,b),angle)) for a in np.linspace(-w/2,w/2,max(2,math.ceil(w/.30)+1)) for b in np.linspace(-l/2,l/2,max(2,math.ceil(l/.30)+1))}
 def verify_site(self,p,yaw,model,dim,height,r,allowed,road_h=None,upper=None):
  cells=self.footprint(p,yaw,dim);vals=[self.world.surface(x,z) for x,z in cells]
  if any(self.locked(x,z) for x,z in cells) or not vals or any(not f or b not in allowed for h,b,f in vals) or len({h for h,b,f in vals})!=1:return None
  h=vals[0][0];y=h+1
  if road_h is not None and abs(road_h-h)>1:return None
  if self.traffic.query([p])[0][0]<r+4.0 or self.walk.query([p])[0][0]<r+1.0:return None
  if not self.old_clear(p,y,r,height) or not self.new_clear(p,y,r,height):return None
  top=upper or dim;ucells=self.footprint(p,yaw,top)
  try:
   if any(self.locked(x,z) for x,z in ucells):return None
   for x,z in ucells:
    bottom=y if (x,z) in cells else y+2
    for yy in range(bottom,y+math.ceil(height)):
     if self.world.get(x,yy,z) not in AIR:return None
  except ValueError:return None
  # At least one neighboring clear standing cell, and at least two open sides.
  # Trees/utilities on grass can be away from sidewalks; same safety check.
  nearby=[]
  for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
   q=np.array(p)+np.array([dx,dz])*(r+.9);a,b=cell(q);hh,bb,ok=self.world.surface(a,b)
   if ok and abs(hh-h)<=1 and bb in SITE and not self.locked(a,b):nearby.append([a+.5,hh+1,b+.5])
  if len(nearby)<1:return None
  return {'pos':[float(p[0]),float(y),float(p[1])],'support_cells':[[int(x),y-1,int(z),b] for (x,z),(_,b,_) in zip(cells,vals)],'arrival':nearby[0],'dim':list(dim),'upper':list(top),'height':height,'radius':r,'yaw':float(yaw)}
 def add(self,r,kind,model,evidence,src,text=None,scale=None,quat=None,occupy=True):
  pos=r['pos'];r.update({'kind':kind,'model':model,'evidence':evidence,'source_id':int(src),'scale':scale or [8.,8.,8.],'quat':quat or quaternion_y(r.get('yaw',0.))})
  if text:r['text']=text
  r['id']=len(self.records);self.records.append(r);self.stats[kind]+=1
  if occupy:
   p=[pos[0],pos[2]];self.objects[tuple(np.floor(np.array(p)/8).astype(int))].append((p,pos[1],r.get('radius',.5),r.get('height',2)))
  return r
 def site_options(self,origin,road,maxdist=2.8,junction=False):
  # Snap to actual block centers; true feature points may be displaced only a few meters.
  if junction and road:
   q,u,h,w=road;v=np.array([-u[1],u[0]])
   raw=[q+u*along+v*side*off for along in (0,2,-2,4,-4,6,-6) for off in (2.5,3.5,4.5,5.5,6.5,8,9.5,11) for side in (-1,1)]
  else:raw=[origin+np.array([i,j]) for i in np.arange(-math.ceil(maxdist),math.ceil(maxdist)+1) for j in np.arange(-math.ceil(maxdist),math.ceil(maxdist)+1)]
  pts=sorted({tuple(np.floor(q)+.5) for q in raw},key=lambda p:math.dist(p,origin))
  return [np.array(p) for p in pts if math.dist(p,origin)<=maxdist]
 def point(self,n,kind,model,dim,height,r,allowed=SITE,limit=2.8,upper=None,junction=False,force_road=False,scale=None):
  origin=self.xy(n);road=self.road(origin,18);t=n['tags']
  if force_road and not road:self.reject[kind+'_no_road']+=1;return None
  for p in self.site_options(origin,road,limit,junction):
   if road:
    q,u,h,w=road;yaw=face(q-p)
   else:h=None;yaw=0.
   a=self.verify_site(p,yaw,model,dim,height,r,allowed,h,upper)
   if a:
    a.update({'mapped_xy':origin.tolist(),'displacement_m':round(math.dist(p,origin),2),'tags':t})
    if kind=='stop_sign':a['text']='PARE'
    return self.add(a,kind,model,'mapped_point_roadside_inferred' if junction else 'mapped_point',n['id'],a.get('text'),scale=scale)
  self.reject[kind+'_no_fit']+=1;return None
 def existing_support(self,n):
  p=self.xy(n);seen=[]
  def support(b):
   return b in ('iron_block','iron_bars','smooth_stone','stone','cobblestone','polished_andesite','stone_bricks','light_gray_concrete','gray_concrete','white_concrete','andesite','lightning_rod','chain') or b.endswith(('_wall','_fence','_fence_gate','_log'))
  for x,z in sorted({cell(p+np.array([a,b])) for a in range(-2,3) for b in range(-2,3)},key=lambda q:math.dist(q,p)):
   if self.locked(x,z):continue
   try:y,bk=self.world.top(x,z)
   except ValueError:continue
   seen.append([int(x),int(y),int(z),bk])
   if not support(bk):continue
   low=[]
   for dx,dz in ((3,0),(-3,0),(0,3),(0,-3),(3,3),(3,-3),(-3,3),(-3,-3)):
    gy,b,ok=self.world.surface(x+dx,z+dz)
    if -1610<gy<-1450 and b in SITE|GRAY:low.append(gy)
   if len(low)<3:continue
   g=int(np.median(low))
   if not 4<=y-g<=32:continue
   # Narrow, elevated support: no adjacent roof of comparable height.
   if any(self.world.get(x,y-i,z) not in AIR and not support(self.world.get(x,y-i,z)) for i in range(0,min(5,y-g))):continue
   if sum(support(self.world.get(x,y-i,z)) for i in range(0,min(7,y-g)))<3:continue
   high=0
   for dx,dz in ((2,0),(-2,0),(0,2),(0,-2)):
    try:high+=self.world.top(x+dx,z+dz)[0]>=y-1
    except ValueError:pass
   if high>=2:continue
   self.stats['existing_mapped_utility_supports']+=1
   return {'pos':[x+.5,g+1.,z+.5],'cable_y':y+1.15,'evidence':'mapped_existing_voxel_support','top_block':bk,'support_top':[x,y,z],'source_id':n['id']}
  if len(self.audit)<12:self.audit.append({'node':n['id'],'kind':'utility_no_fit','nearby_top':seen[:9]})
  return None
 def existing_tree(self,n):
  p=self.xy(n)
  for a in range(-2,3):
   for b in range(-2,3):
    x,z=cell(p+np.array([a,b]))
    try:y,k=self.world.top(x,z)
    except ValueError:continue
    if not k.endswith('_leaves'):continue
    for i in range(1,8):
     try:
      if any(self.world.get(x+dx,y-i,z+dz).endswith(('_log','_wood')) for dx,dz in ((0,0),(1,0),(-1,0),(0,1),(0,-1))):
       self.stats['existing_mapped_trees_preserved']+=1;return True
     except ValueError:continue
  return False
 def mapped(self):
  points=sorted(self.source['points'],key=lambda x:((int(self.xy(x)[0])//512,int(self.xy(x)[1])//512),x['id']))
  line_nodes={n for w in self.source['ways'] if w['tags'].get('power') in ('line','minor_line') for n in w['nodes']}
  for n in points:
   t=n['tags'];h=t.get('highway');a=t.get('amenity');p=t.get('power');r=None
   if h=='crossing':continue
   if h=='street_lamp':
    r=self.point(n,'mapped_lamp','road_lamp',(.34,.34),4.83,.30,limit=2.7,upper=(.5,1.8))
    if r:self.lamps.append(r)
   elif h=='bus_stop' or t.get('public_transport')=='platform' and t.get('bus')=='yes':
    if t.get('shelter')=='yes':r=self.point(n,'bus_shelter','bus_shelter',(2.98,1.52),2.6,1.70,limit=3.0,force_road=True)
    if not r:r=self.point(n,'bus_stop','bus_stop',(.34,.34),2.32,.30,limit=3.3,force_road=True)
   elif h=='traffic_signals':
    r=self.point(n,'traffic_signal','signal_red',(.34,.34),3.38,.35,limit=11.2,upper=(.5,.9),junction=True,force_road=True)
   elif h=='stop':
    r=self.point(n,'stop_sign','stop_post',(.34,.34),2.43,.34,limit=9.0,upper=(.8,.5),junction=True,force_road=True)
   elif a=='bench':r=self.point(n,'bench','bench',(1.90,.70),1.0,1.0,limit=2.5)
   elif a=='waste_basket':r=self.point(n,'waste_bin','waste_bin',(.44,.44),.9,.35,limit=2.5)
   elif a=='bicycle_parking':r=self.point(n,'bike_rack','bike_rack',(1.35,.63),.82,.8,limit=2.5)
   elif t.get('natural')=='tree':
    if self.existing_tree(n):continue
    tag=' '.join(t.get(k,'') for k in ('genus','species','leaf_type')).lower();palm=any(q in tag for q in ('cocos','arec','palma','palm','phoenix','roystonea'))
    r=self.point(n,'mapped_tree','palm' if palm else 'tropical_tree',(.42,.42),5.0,1.7,GARDEN,limit=1.5,upper=(4.,4.) if palm else (3.,3.))
   elif p in ('pole','tower') and n['id'] in line_nodes:
    old=self.existing_support(n)
    if old:self.poles[n['id']]=old;continue
    if p=='tower':
     # A mapped tower is not a street pole. Use a distinct generic lattice model.
     try:height=float(re.sub('[^0-9.]','',t.get('height','10.0')))
     except ValueError:height=10.
     if not 6<=height<=22:continue
     r=self.point(n,'utility_tower','utility_tower',(1.6,1.6),height,1.75,SITE,limit=2.1,upper=(3.3,2.),scale=[8.,8.*height/9.6,8.])
     if r:r['cable_y']=r['pos'][1]+height-.15
    else:
     r=self.point(n,'utility_pole','utility_pole',(.35,.35),6.65,.50,SITE,limit=2.2,upper=(1.1,1.1))
     if r:r['cable_y']=r['pos'][1]+6.35
    if r:self.poles[n['id']]=r
  print('MAPPED',dict(self.stats),dict(self.reject),flush=True)
  print('UTILITY SUPPORT DIAGNOSTICS',json.dumps(self.audit,default=lambda x:x.item()),flush=True)
 def signs(self):
  by=collections.defaultdict(list)
  for n,neighbors in self.roads.neigh.items():
   if len(neighbors)<3:continue
   names={}
   for j,sgn in self.roads.at[n]:
    a,b,u,w=self.roads.segs[j];t=w['tags'];name=t.get('name','').strip()
    if not name or len(name)>85 or t.get('highway') in ('service','primary_link','secondary_link','tertiary_link'):continue
    names.setdefault(name,(u*sgn,w))
   if not names:continue
   p=self.roads.nodes[n]
   for name,(u,w) in names.items():
    priority=0 if w['tags']['highway'] in ('primary','secondary','tertiary') else 1
    by[tuple(np.floor(p/512).astype(int))].append((priority,n,name,u,w,p))
  for values in by.values():values.sort(key=lambda t:(t[0],t[1],t[2]))
  seen=set();locations=collections.defaultdict(list)
  for layer in range(60):
   for key,vals in sorted(by.items()):
    if layer>=len(vals):continue
    _,n,name,u,w,p=vals[layer]
    if self.stats['street_name']>=1800:
     print('STREET NAMES',self.stats['street_name'],flush=True);return
    if any(math.dist(p,q)<170 for q in locations[name]):continue
    if n in seen:continue
    road=self.road(p,10)
    if not road:continue
    q,_,h,_=road;v=np.array([-u[1],u[0]])
    options=[p+u*along+v*side*off for along in (4,6,8,2) for off in (3.4,4.5,5.5,6.5,7.5,9,10.5) for side in (-1,1)]
    for target in options:
     target=np.floor(target)+.5;yaw=face(p-target)
     r=self.verify_site(target,yaw,'street_sign',(.34,.34),2.52,.40,SITE,h,(1.6,.6))
     if r:
      r.update({'source_node_id':n,'mapped_xy':p.tolist(),'displacement_m':round(math.dist(target,p),2),'street_name':name})
      self.add(r,'street_name','street_sign','mapped_street_name_inferred_sign_location',w['id'],name);seen.add(n);locations[name].append(p);break
  print('STREET NAMES',self.stats['street_name'],flush=True)
 def lit(self):
  # Only roads explicitly lit=yes. Spacing and model are inferred.
  ways=[w for w in self.source['ways'] if w['tags'].get('lit')=='yes' and w['tags'].get('highway') in ('primary','secondary','tertiary','unclassified','residential','living_street','pedestrian','footway','cycleway') and w['tags'].get('bridge') not in ('yes','viaduct') and w['tags'].get('tunnel') in (None,'no')]
  ways.sort(key=lambda w:w['id'])
  lampgrid=collections.defaultdict(list)
  for r in self.lamps:
   q=np.array(r['pos'])[[0,2]];lampgrid[tuple(np.floor(q/25).astype(int))].append(q)
  def spaced(p):
   x,z=np.floor(p/25).astype(int)
   return all(math.dist(p,q)>22 for a in range(x-1,x+2) for b in range(z-1,z+2) for q in lampgrid[a,b])
  for w in ways:
   if self.stats['inferred_lamp']>=1800:break
   pts=[project(self.one,lat,lon) for lon,lat in w['coords']];line=LineString(pts)
   if line.length<30:continue
   for d in np.arange(15,line.length-4,38):
    p=np.array(line.interpolate(d).coords[0]);road=self.road(p,9)
    if not road or not spaced(p):continue
    q,u,h,_=road;v=np.array([-u[1],u[0]])
    for offset in (3,4,5,6,7,8,9,10,12):
     for side in (-1,1):
      target=np.floor(q+v*side*offset)+.5
      if not spaced(target):continue
      yaw=face(q-target);r=self.verify_site(target,yaw,'road_lamp',(.34,.34),4.83,.30,SITE,h,(.5,1.8))
      if r:
       r.update({'mapped_xy':p.tolist(),'displacement_m':round(math.dist(target,p),2),'tags':w['tags']})
       self.add(r,'inferred_lamp','road_lamp','explicit_lit_road_inferred_spacing',w['id']);self.lamps.append(r);lampgrid[tuple(np.floor(target/25).astype(int))].append(target);break
     else:continue
     break
  print('LIGHTING',self.stats['mapped_lamp'],self.stats['inferred_lamp'],flush=True)
 def coastal_palms(self):
  trees=collections.defaultdict(list)
  for r in self.records:
   if r['kind']=='mapped_tree':
    p=np.array(r['pos'])[[0,2]];trees[tuple(np.floor(p/18).astype(int))].append(p)
  def spaced(p):
   x,z=np.floor(p/18).astype(int)
   return all(math.dist(p,q)>16 for a in range(x-1,x+2) for b in range(z-1,z+2) for q in trees[a,b])
  for w in self.source['ways']:
   t=w['tags']
   if self.stats['inferred_waterfront_palm']>=240:break
   if t.get('highway') not in ('footway','pedestrian','cycleway') and not any(t.get(k) in ('yes','both','separate') for k in ('sidewalk','sidewalk:both')):continue
   line=LineString([project(self.one,lat,lon) for lon,lat in w['coords']])
   if line.length<30:continue
   for d in np.arange(15,line.length-5,28):
    p=np.array(line.interpolate(d).coords[0]);v=unit(np.array(line.interpolate(min(line.length,d+2)).coords[0])-np.array(line.interpolate(d-2).coords[0]));v=np.array([-v[1],v[0]])
    if not spaced(p):continue
    for side in (-1,1):
     # Only actual waterfront proximity; water must be physically present in the save.
     if not any(self.ground(p+v*side*r)[1]=='water' for r in (12,22,35,48)):continue
     for off in (2.5,4,6,8,10):
      target=np.floor(p+v*side*off)+.5
      if not spaced(target):continue
      r=self.verify_site(target,0,'palm',(.42,.42),5.,1.95,GARDEN,None,(4.1,4.1))
      if r:
       r.update({'mapped_xy':p.tolist(),'displacement_m':round(math.dist(target,p),2),'tags':t})
       self.add(r,'inferred_waterfront_palm','palm','mapped_waterfront_path_inferred_landscape',w['id']);trees[tuple(np.floor(target/18).astype(int))].append(target);break
     else:continue
     break
  print('WATERFRONT PALMS',self.stats['inferred_waterfront_palm'],flush=True)
 def road_rect(self,p,yaw,dim):
  cells=self.footprint(p,yaw,dim);vals=[self.world.surface(x,z) for x,z in cells]
  if any(self.locked(x,z) or (x,z) in self.marked for x,z in cells) or any(not f or b not in GRAY for h,b,f in vals) or len({h for h,b,f in vals})!=1:return None
  h=vals[0][0]
  return {'pos':[float(p[0]),float(h+1.012),float(p[1])],'support_cells':[[int(x),h,int(z),b] for (x,z),(_,b,_) in zip(cells,vals)],'dim':list(dim),'yaw':float(yaw),'height':.01,'radius':max(dim)/2}
 def crossings(self):
  for n in sorted(self.source['points'],key=lambda n:n['id']):
   t=n['tags']
   if t.get('highway')!='crossing':continue
   markings=t.get('crossing:markings','')
   if markings in ('no','unmarked') or t.get('crossing') in ('unmarked','no'):continue
   if not (markings not in ('','no','unmarked') or t.get('crossing') in ('marked','zebra') or t.get('crossing_ref')=='zebra'):continue
   p=self.xy(n);road=self.road(p,4.0)
   if not road:continue
   q,u,h,w=road;v=np.array([-u[1],u[0]])
   if math.dist(p,q)>3.5:continue
   # Only explicit zebra/marked crossings; validate complete stripes independently.
   theta=math.degrees(math.atan2(float(u[0]),float(u[1])));r0=None
   for count in (9,7,5,3):
    rows=[];used=set()
    for off in (np.arange(count)-(count-1)/2)*.74:
     center=q+v*off;r=self.road_rect(center,theta,(.43,2.7))
     if not r or abs(r['pos'][1]-h-1.012)>.01:break
     rows.append(r);used.update((x,z) for x,_,z,_ in r['support_cells'])
    else:
     if len(rows)>=3:r0=(rows,used);break
   if not r0:continue
   rows,used=r0
   # A crossing is grouped; all stripe geometry is completely on verified grey road.
   for r in rows:
    r.update({'mapped_xy':p.tolist(),'tags':t});self.add(r,'crosswalk_stripe','road_white','mapped_marked_crossing',n['id'],scale=[8*.43,8.,8*2.7],occupy=False)
   self.marked.update(used);self.stats['distinct_crossings']+=1
  print('CROSSINGS',self.stats['distinct_crossings'],self.stats['crosswalk_stripe'],flush=True)
 def parking(self):
  for w in self.source['ways']:
   if w['tags'].get('amenity')!='parking' or w['tags'].get('access') in ('private','no') or w['coords'][0]!=w['coords'][-1]:continue
   poly=Polygon([project(self.one,lat,lon) for lon,lat in w['coords']])
   if not poly.is_valid or poly.area<95 or poly.area>30000:continue
   box=list(poly.minimum_rotated_rectangle.exterior.coords);a,b=max(zip(box,box[1:]),key=lambda v:math.dist(*v));u=unit(np.array(b)-a);v=np.array([-u[1],u[0]]);p=np.array(poly.representative_point().coords[0]);theta=math.degrees(math.atan2(float(v[0]),float(v[1])))
   if self.traffic.query([p])[0][0]<12:continue
   for center in (p,p+v*3,p-v*3,p+u*4,p-u*4):
    rows=[];used=set()
    for offset in (-3.75,-1.25,1.25,3.75):
     q=center+u*offset
     if not all(poly.contains(Point(q+v*i)) for i in (-2.3,0,2.3)):break
     r=self.road_rect(q,theta,(.10,4.5))
     if not r or not all(poly.buffer(-.15).contains(Point(x+.5,z+.5)) for x,_,z,_ in r['support_cells']):break
     rows.append(r);used.update((x,z) for x,_,z,_ in r['support_cells'])
    else:
     for r in rows:self.add(r,'parking_line','road_white','mapped_parking_polygon_inferred_bays',w['id'],scale=[.8,8.,36.],occupy=False)
     self.marked.update(used);self.stats['parking_areas']+=1;self.stats['parking_bays']+=3;break
  print('PARKING',self.stats['parking_areas'],flush=True)
 def wires(self):
  known={n['id'] for n in self.source['points'] if n['tags'].get('power') in ('pole','tower')}
  seen=set()
  for w in self.source['ways']:
   if w['tags'].get('power') not in ('line','minor_line'):continue
   ids=w['nodes'];pts=[np.array(project(self.one,lat,lon)) for lon,lat in w['coords']];indices=[i for i,n in enumerate(ids) if n in known]
   for i,j in zip(indices,indices[1:]):
    a,b=ids[i],ids[j]
    if a not in self.poles or b not in self.poles or tuple(sorted((a,b))) in seen:continue
    seen.add(tuple(sorted((a,b))))
    if any(LineString([pts[i],pts[j]]).distance(Point(t))>1.3 for t in pts[i+1:j]):continue
    A=self.poles[a];B=self.poles[b]
    x,y,z=A['pos'];X,Y,Z=B['pos'];p=np.array([x,A['cable_y'],z]);q=np.array([X,B['cable_y'],Z]);L=math.dist(p,q)
    if not 4<=L<=100:continue
    self.stats['mapped_candidate_wire_spans']+=1
    ok=True;oldcable=0;interior=0
    for p2 in line_samples(p,q,.8):
     x,y,z=map(float,p2);ix,iz=math.floor(x),math.floor(z);near=min(math.dist(p2,p),math.dist(p2,q))<=2.5
     if self.locked(ix,iz):ok=False;self.reject['wire_protected']+=1;break
     try:
      # Endpoint support blocks are below the aerial cable attachment; only the
      # actual wire-height cells are required clear there.
      if any(self.world.get(ix,math.floor(y)+h,iz) not in AIR for h in (0,1)):ok=False;self.reject['wire_collision']+=1;break
      if not near:
       interior+=1;sy,bk=self.world.top(ix,iz)
       if sy>y-4:
        ok=False
        if bk in ('iron_bars','chain','black_concrete','blackstone_wall','iron_block') and abs(sy-y)<2:oldcable+=1
        else:self.reject['wire_ground_clearance']+=1;break
     except ValueError:ok=False;self.reject['wire_missing_chunk']+=1;break
    if not ok:
     if interior>=3 and oldcable>=.6*interior:self.stats['possible_existing_wire_spans_retained']+=1
     continue
    r={'pos':((p+q)/2).tolist(),'yaw':0.,'height':0.,'radius':L/2,'endpoints':[p.tolist(),q.tolist()],'source_nodes':[a,b],'support_cells':[r['support_top']+[r['top_block']] for r in (A,B) if 'support_top' in r]}
    self.add(r,'utility_wire','wire','mapped_power_way_between_verified_supports',w['id'],scale=[8.,8.,8.*L],quat=align_z(q-p),occupy=False)
  print('WIRES',self.stats['utility_wire'],'candidates',self.stats['mapped_candidate_wire_spans'],'existing',self.stats['possible_existing_wire_spans_retained'],flush=True)
 def businesses(self):
  src=json.loads(self.z.read('osm_interiors.json'));near=json.loads(self.z.read('osm_poi_buildings.json'))
  ways={str(w['id']):w for w in near['buildings']};ways.update({str(w['id']):w for w in src['buildings']})
  rows=list(csv.DictReader(self.z.read('building_use_audit.csv').decode().splitlines()))
  eligible=[r for r in rows if r['status']=='matched' and r['category'] not in ('residential','industrial') and r.get('name') and len(r['name'])<=75 and r['osm_way_id'] in ways]
  eligible.sort(key=lambda r:r['osm_way_id']);seen=set()
  for row in eligible:
   w=ways[row['osm_way_id']];poly=Polygon([project(self.one,lat,lon) for lon,lat in w['coords']]);p=np.array(poly.centroid.coords[0]);road=self.road(p,28)
   if not road:continue
   q,u,h,rw=road;name=row['name'].strip()
   if (name,tuple(np.floor(p/40).astype(int))) in seen:continue
   # Candidate outer wall faces closest to actual road, at realistic signage height.
   pts=point_rows(poly.exterior,1.0);pts.sort(key=lambda a:math.dist(a,q))
   found=False
   for e in pts[:40]:
    for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
     d=np.array([dx,dz]);t=np.array([-dz,dx])
     for shift in (-.6,.0,.6):
      outside=np.floor(e-d+shift*t)+.5;wall=outside+d
      if not poly.buffer(.7).contains(Point(wall)) or poly.buffer(-.45).contains(Point(outside)):continue
      a,b=cell(outside);g,block,ok=self.world.surface(a,b)
      if not ok or block not in SITE or abs(g-h)>1 or self.locked(a,b):continue
      # Two neighboring full wall blocks; no signs on glass, doors, or open gaps.
      center=outside+t*.5+d*.47;pos=[float(center[0]),float(g+2.55),float(center[1])]
      cells=[cell(outside),cell(outside+t)];walls=[cell(wall),cell(wall+t)]
      try:
       if any(self.locked(x,z) for x,z in cells+walls):continue
       if any(self.world.get(x,g+dy,z) not in PLAIN for x,z in cells for dy in (1,2,3)):continue
       def solid(B):return ('_concrete' in B and '_powder' not in B or '_terracotta' in B or B in ('stone_bricks','bricks','smooth_stone','quartz_block','terracotta','smooth_sandstone','sandstone','calcite'))
       if not all(solid(self.world.get(x,g+dy,z)) for x,z in walls for dy in (2,3)):continue
      except ValueError:continue
      if math.dist(center,q)>24 or self.traffic.query([center])[0][0]<3.5 or not self.old_clear(center,g+1,1.,3.5) or not self.new_clear(center,g+1,1.1,3.5):continue
      rr={'pos':pos,'yaw':face(-d),'height':.48,'radius':1.0,'support_cells':[[x,g,z,self.world.get(x,g,z)] for x,z in cells],'wall_cells':[[x,g+dy,z,self.world.get(x,g+dy,z)] for x,z in walls for dy in (2,3)],'front_cells':[[x,g+dy,z] for x,z in cells for dy in (2,3)],'mapped_xy':p.tolist(),'category':row['category'],'evidence_way':row['osm_way_id'],'arrival':[a+.5,g+1,b+.5]}
      self.add(rr,'business_sign','business_sign','source_named_public_building_inferred_sign',int(row['osm_way_id']),name);seen.add((name,tuple(np.floor(p/40).astype(int))));found=True;break
     if found:break
    if found:break
  print('BUSINESSES',self.stats['business_sign'],flush=True)
 def curbs(self):
  # Existing sidewalk/road boundary: decorate only where actual two-material geometry
  # is flat and continuous. No blocks added to road, no traffic obstacle.
  for w in sorted(self.source['ways'],key=lambda w:w['id']):
   t=w['tags']
   if self.stats['curb_segments']>=650:break
   if t.get('highway') not in ('primary','secondary','tertiary','residential','unclassified') or not any(t.get(k) in ('yes','both','left','right','separate') for k in ('sidewalk','sidewalk:left','sidewalk:right','sidewalk:both')):continue
   line=LineString([project(self.one,lat,lon) for lon,lat in w['coords']])
   for d in np.arange(13,line.length-3,32):
    p=np.array(line.interpolate(d).coords[0]);road=self.road(p,6)
    if not road:continue
    q,u,h,_=road
    # Only near cardinal alignments; the original raster edge must support each segment.
    i=int(np.argmax(abs(u)));axis=np.zeros(2);axis[i]=1;v=np.array([-axis[1],axis[0]])
    if abs(np.dot(axis,u))<.97:continue
    theta=math.degrees(math.atan2(float(axis[0]),float(axis[1])))
    for side in (-1,1):
     hit=False
     for off in range(2,10):
      target=np.floor(q+side*v*off)+.5;edge=target-side*v
      for L in (5,3):
       c=[cell(target+axis*i) for i in range(-L//2+1,L//2+1)]
       e=[cell(np.array([x+.5,z+.5])-side*v) for x,z in c]
       vals=[self.world.surface(x,z) for x,z in c];rd=[self.world.surface(x,z) for x,z in e]
       if any(self.locked(x,z) or (x,z) in self.marked for x,z in c+e) or not all(f and b in PAVE-GRAY and hh==h for hh,b,f in vals) or not all(f and b in GRAY and hh==h for hh,b,f in rd):continue
       center=target-side*v*.40
       if self.traffic.query([center])[0][0]<4.0 or self.walk.query([center])[0][0]<1.4 or not self.new_clear(center,h+1,L/2,.14) or not self.old_clear(center,h+1,L/2,.5):continue
       r={'pos':[float(center[0]),h+1.,float(center[1])],'yaw':theta,'height':.135,'radius':L/2,'support_cells':[[x,h,z,b] for (x,z),(_,b,_) in zip(c,vals)],'adjacent_road_cells':[[x,h,z,b] for (x,z),(_,b,_) in zip(e,rd)],'length_m':L}
       self.add(r,'curb_segments','curb','tagged_sidewalk_existing_voxel_road_edge',w['id'],scale=[8.,8.,8.*L]);self.marked.update(c);self.stats['curb_metres']+=L;hit=True;break
      if hit:break
  print('CURBS',self.stats['curb_segments'],self.stats['curb_metres'],flush=True)
 def run(self):
  self.mapped();self.signs();self.lit();self.coastal_palms();self.crossings();self.parking();self.businesses();self.curbs();self.wires()
  self.stats['terrain_surface_columns_checked']=self.world.lookups;self.stats['total_new_displays']=len(self.records)
  assert len(self.records)>=100 and self.stats['street_name']>=10,dict(self.stats)
  write(self.work/'street_placements.json',self.records);write(self.work/'planning_report.json',{'stats':dict(self.stats),'rejected':dict(self.reject),'source':self.source['provenance'],'protected_chunks':len(self.protected),'baseline_sha256':BASE_SHA,'utility_diagnostics':self.audit})
  print('PLAN VERIFIED',json.dumps(dict(self.stats)),flush=True)
if __name__=='__main__':Plan(Path(sys.argv[1]),Path(sys.argv[2])).run()
