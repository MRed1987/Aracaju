"""Plan road loops using the OSM street topology and the actual saved voxel surface."""
import math,collections,functools,sys,json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
PREFIX='saves/Aracaju Ultimate/'
ROAD={'gray_concrete','gray_terracotta','cyan_terracotta','gray_concrete_powder','light_gray_concrete','white_concrete','yellow_concrete','light_gray_concrete_powder','white_concrete_powder','yellow_concrete_powder'}
PAVE={'smooth_stone','light_gray_concrete','light_gray_concrete_powder','polished_andesite','stone_bricks','andesite','stone','smooth_sandstone','sandstone','gravel','cobblestone','bricks'}
FOUND={'stone','gravel','dirt','coarse_dirt','sand','sandstone','deepslate','cobblestone','andesite','stone_bricks','gray_concrete','gray_terracotta','light_gray_concrete'}
DIM={'car':(2.05,4.2,0.83),'bus':(2.6,7.2,.65),'cart':(1.9,5.0,.38)}
def project(one,lat,lon):
 r=6371000*math.cos(math.radians(one['origin_lat']))*one['scale']
 merc=lambda a:math.log(math.tan(math.pi/4+math.radians(a)/2))
 return r*math.radians(lon-one['origin_lon']),-r*(merc(lat)-merc(one['origin_lat']))
class Terrain(World):
 def __init__(self,z,cache):
  super().__init__(cache);self.z=z;self.names=set(z.namelist());self.hm={};self.lookups=0
 def region(self,x,z,kind='region'):
  n=f'{kind}/r.{x//32}.{z//32}.mca';p=self.root/n
  if not p.exists() and PREFIX+n in self.names:
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(self.z.read(PREFIX+n))
  return p
 def chunk(self,cx,cz):
  k=cx,cz
  if k not in self.chunks and len(self.chunks)>120:
   d=next(iter(self.chunks));self.chunks.pop(d);self.hm.pop(d,None)
  return super().chunk(cx,cz)
 @functools.lru_cache(maxsize=400000)
 def surface(self,x,z):
  self.lookups+=1
  try:
   c=self.chunk(x//16,z//16);key=x//16,z//16
   if key not in self.hm:
    raw=get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE')
    self.hm[key]=unpack_longs(raw,12,256).reshape(16,16)+int(get(c.d,'yPos',-127))*16-1
   y=int(self.hm[key][z%16,x%16]);b=c.get(x,y,z)
   if b in AIR:y,b=c.top(x,z)
   if not -1610<y<-1450:return -9999,'air',False
   foundation=c.get(x,y-1,z) in FOUND and c.get(x,y-2,z) in FOUND
   # Only actual fully open ground, never a slab/roof or occupied column.
   clear=all(c.get(x,y+i,z) in AIR for i in range(1,5))
   return y,b,foundation and clear
  except (ValueError,TypeError,FileNotFoundError):return -9999,'air',False
 @functools.lru_cache(maxsize=6000)
 def entity_points(self,cx,cz):
  raw=read_region_chunk(self.region(cx,cz,'entities'),cx,cz)
  if not raw:return []
  out=[]
  for e in listv(Reader(raw).root()[1],'Entities'):
   p=listv(e,'Pos')
   if len(p)==3:out.append(p)
  return out
 def old_objects(self,xy,y,r=5):
  x0,z0=np.floor(np.min(xy,axis=0)-r).astype(int);x1,z1=np.ceil(np.max(xy,axis=0)+r).astype(int)
  points=[]
  for cx in range(x0//16,x1//16+1):
   for cz in range(z0//16,z1//16+1):
    for x,h,z in self.entity_points(cx,cz):
     if min(y)-1<=h<=max(y)+5:points.append([x,z])
  return cKDTree(points) if points else None
def sample(points,step):
 p=np.vstack([points,points[0]]);d=np.linalg.norm(np.diff(p,axis=0),axis=1)
 p=p[np.r_[True,d>1e-5]];dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 n=max(12,math.ceil(dist[-1]/step));s=np.linspace(0,dist[-1],n,endpoint=False)
 return np.column_stack([np.interp(s,dist,p[:,i]) for i in range(2)]),float(dist[-1])
def tangent(q):
 d=np.roll(q,-2,axis=0)-np.roll(q,2,axis=0);n=np.linalg.norm(d,axis=1)
 if n.min()<.01:return None
 return d/n[:,None]
def graph(source,one):
 nodes={};neigh=collections.defaultdict(set);edges={}
 for w in source['ways']:
  t=w['tags']
  if t.get('bridge') not in (None,'no') or t.get('tunnel') not in (None,'no') or t.get('oneway') in ('reversible','alternating'):continue
  fw=t.get('oneway')!='-1';rv=t.get('oneway') not in ('yes','1','true') and not(t.get('junction')=='roundabout' and t.get('oneway')!='no')
  if t.get('oneway')=='-1':rv=True
  for i,node in enumerate(w['nodes']):nodes[node]=project(one,w['coords'][i][1],w['coords'][i][0])
  for a,b in zip(w['nodes'],w['nodes'][1:]):
   if a==b or math.dist(nodes[a],nodes[b])<.10:continue
   neigh[a].add(b);neigh[b].add(a)
   if fw:edges[a,b]=(w['id'],t)
   if rv:edges[b,a]=(w['id'],t)
 return nodes,neigh,edges
def loops(source,one):
 nodes,neigh,edges=graph(source,one)
 # Planar street faces using the actual angular order at each OSM node.
 # Disregard dead ends: iterative 2-core preserves closed circuits.
 deg={n:len(v) for n,v in neigh.items()};queue=collections.deque(n for n,v in deg.items() if v<2)
 while queue:
  a=queue.popleft()
  if a not in neigh:continue
  for b in list(neigh[a]):
   neigh[b].discard(a)
   if len(neigh[b])==1:queue.append(b)
  del neigh[a]
 order={n:sorted(v,key=lambda b:math.atan2(nodes[b][1]-nodes[n][1],nodes[b][0]-nodes[n][0])) for n,v in neigh.items()}
 seen=set();unique=set();out=[]
 for a in order:
  for b in order[a]:
   if (a,b) in seen:continue
   face=[];origin=(a,b);cur=origin
   for _ in range(1600):
    if cur in seen:break
    seen.add(cur);u,v=cur;face.append(u)
    l=order[v];cur=(v,l[(l.index(u)-1)%len(l)])
    if cur==origin:break
   if cur!=origin or len(face)<4 or len(set(face))!=len(face):continue
   key=frozenset(face)
   if key in unique:continue
   unique.add(key)
   q=np.array([nodes[n] for n in face]);_,length=sample(q,2)
   if not 95<=length<=1150 or np.ptp(q[:,0])>450 or np.ptp(q[:,1])>450:continue
   area=.5*abs(float(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1))))
   if area<250:continue
   for f in (face,face[::-1]):
    pairs=list(zip(f,f[1:]+f[:1]))
    if all(p in edges for p in pairs):
     pp=np.array([nodes[n] for n in f]);ways=sorted({edges[p][0] for p in pairs});names=sorted({edges[p][1].get('name','') for p in pairs}-{''})
     hw=[edges[p][1].get('highway') for p in pairs]
     out.append({'points':pp,'center':pp.mean(axis=0),'length':length,'ways':ways,'names':names,'main_road':any(h in ('primary','secondary','tertiary') for h in hw)})
     break
 return out
def validate(w,points,kind,old,existing,detail=True):
 width,length,step=DIM[kind];q,L=sample(points,.38);u=tangent(q)
 if u is None:return None
 # Strict maximum turning angle, no sudden reverse or discontinuity across the loop.
 yaw=np.rad2deg(np.arctan2(-u[:,0],u[:,1]));turn=(np.roll(yaw,-1)-yaw+180)%360-180
 if np.max(abs(turn))>17:return None
 if old and np.min(old.query(q[::3])[0])<8.5:return None
 if existing and np.min(existing.query(q[::3])[0])<8.5:return None
 v=np.column_stack([-u[:,1],u[:,0]])
 # Cheap centerline screening followed by the complete oriented swept footprint.
 for x,z in np.unique(np.floor(q[::4]).astype(int),axis=0):
  y,b,f=w.surface(int(x),int(z))
  if not f or b not in ROAD:return None
 # Dense swept samples at 0.4m in both footprint axes, including corners.
 offset=np.array([(a,b) for a in np.linspace(-length/2,length/2,math.ceil(length/.40)+1) for b in np.linspace(-width/2,width/2,math.ceil(width/.40)+1)])
 footprint=q[:,None,:]+u[:,None,:]*offset[None,:,0,None]+v[:,None,:]*offset[None,:,1,None]
 xy=np.floor(footprint).astype(int);unique,inv=np.unique(xy.reshape(-1,2),axis=0,return_inverse=True)
 heights=[]
 for x,z in unique:
  y,b,f=w.surface(int(x),int(z))
  if not f or b not in ROAD:return None
  heights.append(y)
 hs=np.array(heights)[inv].reshape(len(q),-1);top=np.max(hs,axis=1)
 if np.max(top-hs.min(axis=1))>1 or np.max(abs(np.roll(top,-1)-top))>1:return None
 obj=w.old_objects(q,top)
 if obj and np.min(obj.query(q[::2])[0])<max(2.75,length/2+.5):return None
 fr,dist=sample(points,step);_,idx=cKDTree(q).query(fr);fu=tangent(fr)
 if fu is None:return None
 angles=np.rad2deg(np.arctan2(-fu[:,0],fu[:,1]))
 if np.max(abs((np.roll(angles,-1)-angles+180)%360-180))>32:return None
 # The local maximum height under the body avoids clipping over single-block slopes.
 yy=top[idx]+1.025
 if np.max(abs(np.roll(yy,-1)-yy))>1.01:return None
 frames=[{'x':round(float(x),3),'y':round(float(y),3),'z':round(float(z),3),'yaw':round(float(a),2)} for (x,z),y,a in zip(fr,yy,angles)]
 return {'frames':frames,'length_m':round(dist,2),'footprint_cells':len(unique),'swept_samples':int(xy.size//2),'max_footprint_height_difference':int(np.max(top-hs.min(axis=1)))}
def points_for(q,offset=0,sigma=3.0):
 p,_=sample(q,.55);p=gaussian_filter1d(p,sigma/.55,axis=0,mode='wrap')
 if offset:
  u=tangent(p)
  if u is None:return p
  # Brazilian right-hand traffic; +X is right when driving south (-? local direction).
  p=p+np.column_stack([-u[:,1],u[:,0]])*offset
 return p
def pedestrian(w,r,old,new,avoid):
 frames=r['frames'];q=np.array([[f['x'],f['z']] for f in frames]);vehicle=cKDTree(q)
 for j in np.linspace(0,len(q)-1,min(55,len(q)),dtype=int):
  f=frames[j];t=math.radians(f['yaw']);u=np.array([-math.sin(t),math.cos(t)]);v=np.array([u[1],-u[0]])
  for side in (-1,1):
   for off in (4.5,5.5,6.5,8,10):
    c=q[j]+side*v*off
    for half in (9,6,4):
     line=np.linspace(c-u*half,c+u*half,math.ceil(2*half/.24)+1)
     if min(vehicle.query(line)[0])<3.6:continue
     if old and min(old.query(line)[0])<3:continue
     if new and min(new.query(line)[0])<3.6:continue
     if avoid and min(cKDTree(avoid).query(line)[0])<2:continue
     cells=np.unique(np.floor((line[:,None,:]+np.array([[0,0],[.32,.32],[-.32,.32],[.32,-.32],[-.32,-.32]])[None,:,:]).reshape(-1,2)).astype(int),axis=0)
     H=[]
     for x,z in cells:
      h,b,clear=w.surface(int(x),int(z))
      if not clear or b not in PAVE:break
      H.append(h)
     else:
      if max(H)!=min(H) or abs(H[0]-(f['y']-1))>1.05:continue
      obj=w.old_objects(line,H)
      if obj and min(obj.query(line)[0])<1.6:continue
      # Out and back, dwell at pavement endpoints before turning.
      y=H[0]+1.025;a=math.degrees(math.atan2(-u[0],u[1]))
      out=[{'x':round(float(x),3),'y':y,'z':round(float(z),3),'yaw':round(a,2)} for x,z in line]
      rev=[dict(p,yaw=round((a+360)%360-180,2)) for p in out[::-1]]
      seq=[out[0]]*10+out+[out[-1]]*10+rev
      return {'frames':seq,'length_m':4*half,'footprint_cells':len(cells),'swept_samples':len(line)*5}
 return None
