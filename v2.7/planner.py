"""Plan scenery and motion on measured block surfaces of the previous release.
Nothing is placed by imagined coordinates alone. Every accepted footprint is checked."""
from pathlib import Path
import math,json,collections,zipfile,sys
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4' if (P.parent/'v2.4').exists() else P.parent/'previous/v2.4'))
from nbt import *
AREAS={'caranguejo':(5741,-2232),'arcos':(6034,-2571),'pitu':(6481,-3365),'oceanario':(6824,-3676),'aruana':(2865,1665),'mercado':(5967,-11632),'centro':(5655,-10975),'mirante':(6094,-8848),'por_do_sol':(-5132,9892),'ilha':(-6460,15130),'sementeira':(5372,-7298)}
SAND=1;PAVE=2;ROAD=3;WATER=4;GRASS=5
ROADBLOCK={'gray_concrete','gray_terracotta','cyan_terracotta','gray_concrete_powder'}
PAVEBLOCK={'smooth_stone','light_gray_concrete','light_gray_concrete_powder','white_concrete','white_concrete_powder','yellow_concrete','yellow_concrete_powder','polished_andesite','stone_bricks','andesite','stone','smooth_sandstone','sandstone','gravel','cobblestone','bricks'}
class ZipWorld(World):
 def __init__(self,archive,cache):
  super().__init__(cache);self.z=archive;self.names=set(archive.namelist());self.cache=Path(cache);self.cache.mkdir(parents=True,exist_ok=True)
  self.prefix='saves/Aracaju Ultimate/'
 def pull(self,rel):
  p=self.cache/rel
  if not p.exists() and self.prefix+rel in self.names:
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(self.z.read(self.prefix+rel))
  return p
 def region(self,cx,cz,kind='region'):
  return self.pull(kind+f'/r.{cx//32}.{cz//32}.mca')
 def chunk(self,cx,cz):
  k=(cx,cz)
  if len(self.chunks)>120 and k not in self.chunks:self.chunks.pop(next(iter(self.chunks)))
  return super().chunk(cx,cz)
def frames_from_points(q,height,step):
 q=np.asarray(q,float);p=np.vstack([q,q[0]])
 ds=np.linalg.norm(np.diff(p,axis=0),axis=1);keep=np.r_[True,ds>1e-6];p=p[keep]
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 n=max(12,math.ceil(dist[-1]/step));s=np.linspace(0,dist[-1],n,endpoint=False)
 v=np.column_stack([np.interp(s,dist,p[:,i]) for i in range(2)])
 d=np.roll(v,-1,axis=0)-np.roll(v,1,axis=0);yaw=np.rad2deg(np.arctan2(-d[:,0],d[:,1]))
 return [{'x':round(float(x),3),'y':round(float(height),3),'z':round(float(z),3),'yaw':round(float(a),2)} for (x,z),a in zip(v,yaw)],round(float(dist[-1]),2)
def ellipse(x,z,a,b,theta):
 t=np.linspace(0,2*np.pi,240,endpoint=False);u=a*np.cos(t);v=b*np.sin(t);return np.c_[x+u*np.cos(theta)-v*np.sin(theta),z+u*np.sin(theta)+v*np.cos(theta)]
def disk_samples(r):
 return [(dx,dz) for dx in np.arange(-r,r+.25,.5) for dz in np.arange(-r,r+.25,.5) if dx*dx+dz*dz<=r*r+.1]
class Surface:
 def __init__(self,w,name,r,roads,walks,old):
  self.w=w;self.name=name;self.cx,self.cz=AREAS[name];self.x0=(self.cx-r)//16*16;self.z0=(self.cz-r)//16*16;self.size=math.ceil(2*r/16)*16
  self.h=np.full((self.size,self.size),-2033,np.int16);self.g=np.zeros_like(self.h,np.uint8);self.block=np.zeros_like(self.g,bool);self.checks=0
  # Prior ground-height reference to reject roof surfaces in the city; coast morphology remains broad.
  heights=[f['y']-1 for route in roads+walks if route.get('area')==name and route.get('kind')!='boat' for f in route['frames']]
  if not heights:heights=[-1580]
  ground=float(np.median(heights))
  for cz in range(self.z0//16,(self.z0+self.size)//16):
   for cx in range(self.x0//16,(self.x0+self.size)//16):
    try:c=w.chunk(cx,cz)
    except ValueError:continue
    hm=get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE')
    if not hm:continue
    try:ys=unpack_longs(hm,12,256).reshape(16,16)-2033
    except Exception:continue
    for j in range(16):
     for i in range(16):
      y=int(ys[j,i]);b=c.get(i,y,j)
      if b in AIR:
       for k in range(1,7):
        if c.get(i,y-k,j) not in AIR:y-=k;b=c.get(i,y,j);break
      iz=cz*16-self.z0+j;ix=cx*16-self.x0+i;self.h[iz,ix]=y
      if b=='water' and -1610<y<-1540:self.g[iz,ix]=WATER
      elif b in ('sand','red_sand','smooth_sandstone') and abs(y-ground)<9 and b!='smooth_sandstone':self.g[iz,ix]=SAND
      elif abs(y-ground)<4.0:
       if b in ROADBLOCK:self.g[iz,ix]=ROAD
       elif b in PAVEBLOCK and c.get(i,y-1,j) in ('stone','gravel','dirt','coarse_dirt') and c.get(i,y-2,j) in ('stone','gravel','dirt','coarse_dirt'):self.g[iz,ix]=PAVE
       elif b in ('grass_block','dirt','coarse_dirt','podzol'):self.g[iz,ix]=GRASS
    raw=read_region_chunk(w.region(cx,cz,'entities'),cx,cz)
    if raw:
     for e in listv(Reader(raw).root()[1],'Entities'):
      pos=listv(e,'Pos')
      if len(pos)!=3:continue
      x,y,z=pos;i=int(math.floor(x))-self.x0;j=int(math.floor(z))-self.z0
      if 0<=i<self.size and 0<=j<self.size and abs(y-self.h[j,i])<6:
       self.block[j,i]=True
  # Mark all routes, not merely their starting item displays. Exclusion distances are then used below.
  for r in roads+walks:
   for f in r['frames']:
    i=int(math.floor(f['x']))-self.x0;j=int(math.floor(f['z']))-self.z0
    if 0<=i<self.size and 0<=j<self.size:self.block[j,i]=True
  for x,y,z in old:
   i=math.floor(x)-self.x0;j=math.floor(z)-self.z0
   if 0<=i<self.size and 0<=j<self.size and abs(y-self.h[j,i])<6:self.block[j,i]=True
  self.distance=ndi.distance_transform_edt(~self.block) if self.block.any() else np.full(self.g.shape,9999.)
  self.reserved=np.zeros_like(self.block);self.rdist=np.full(self.g.shape,9999.)
  self.xx,self.zz=np.meshgrid(np.arange(self.size)+self.x0+.5,np.arange(self.size)+self.z0+.5)
  self.near=np.hypot(self.xx-self.cx,self.zz-self.cz)
  self.water_distance=ndi.distance_transform_edt(self.g!=WATER) if (self.g==WATER).any() else np.full(self.g.shape,9999.)
 def idx(self,q):
  a=np.asarray(q);i=np.floor(a[:,0]).astype(int)-self.x0;j=np.floor(a[:,1]).astype(int)-self.z0
  if np.any(i<0)|np.any(i>=self.size)|np.any(j<0)|np.any(j>=self.size):return None
  return j,i
 def accept(self,q,allowed,sep=2.2,height=None,head=3,water=False,raw=True):
  a=np.asarray(q,float);ind=self.idx(a)
  if ind is None:return None
  j,i=ind;h=self.h[j,i]
  if not np.all(np.isin(self.g[j,i],list(allowed))) or not np.all(self.distance[j,i]>=sep) or not np.all(self.rdist[j,i]>=1.1):return None
  if height is None:height=int(h[0])
  if not np.all(h==height):return None
  if raw:
   for iz,ix in set(zip(j.tolist(),i.tolist())):
    X,Z=ix+self.x0,iz+self.z0
    self.checks+=1
    if water:
     if self.w.get(X,height,Z)!='water' or self.w.get(X,height-1,Z)!='water':return None
    if any(self.w.get(X,y,Z) not in AIR for y in range(height+1,height+1+head)):return None
  return height
 def reserve(self,q,r=1.5):
  ind=self.idx(q)
  if ind is None:return
  self.reserved[ind]=True
  self.rdist=ndi.distance_transform_edt(~self.reserved)
  if r>1.5:
   self.reserved |= self.rdist<r
   self.rdist=ndi.distance_transform_edt(~self.reserved)
 def anchors(self,allowed,radius,sep,nearWater=False,limit=900):
  mask=np.isin(self.g,list(allowed))
  # no candidates whose whole circular footprint cannot fit
  d=ndi.distance_transform_edt(mask);ok=(d>=radius+.3)&(self.distance>=sep+radius)&(self.rdist>=radius+1.25)
  if nearWater:
   # prefer mapped sand by actual water, but allow a wide beach.
   score=self.near+np.minimum(self.water_distance,250)*.42
  else:score=self.near
  jj,ii=np.where(ok);sort=np.argsort(score[jj,ii]);take=sort[::max(1,len(sort)//max(limit*6,1))][:limit]
  return [(float(self.xx[jj[k],ii[k]]),float(self.zz[jj[k],ii[k]]),int(self.h[jj[k],ii[k]])) for k in take]
 def place_disk(self,allowed,r,sep=2.3,nearWater=False,head=4):
  for x,z,h in self.anchors(allowed,r,sep,nearWater):
   q=np.array(disk_samples(r))+[x,z]
   if self.accept(q,allowed,sep,height=h,head=head) is not None:
    self.reserve(q,1.8);return [x,h+1.015,z]
  return None
 def circuit(self,kind,variant,allow_road=False):
  if kind=='boat':
   allowed={WATER};r=3.;sizes=((24,12),(18,9),(12,7),(9,6));sep=5.;head=5;speed=.62
  elif kind=='beach_walk':
   allowed={SAND};r=.48;sizes=((19,7),(14,6),(10,4),(6,3));sep=1.7;head=3;speed=.24
  else:
   allowed={PAVE,ROAD} if allow_road else {PAVE};r=1.28;sizes=((19,5),(13,5),(10,4),(8,3),(6,2.7));sep=2.4;head=3;speed=.63
  # Require true level swept disk, not just point centers. No land or object overlap.
  mask=np.isin(self.g,list(allowed));d=ndi.distance_transform_edt(mask)
  jj,ii=np.where((d>=r+.55)&(self.distance>=sep+r)&(self.rdist>=r+1.25))
  order=np.argsort(self.near[jj,ii]+(0.0 if kind=='bike' else self.water_distance[jj,ii]*.0))
  if not len(order):return None
  # spatially spread candidate centers close to the landmark, with deterministic downsampling.
  used=set();candidates=[]
  for k in order:
   i,j=int(ii[k]),int(jj[k]);cell=(i//4,j//4)
   if cell in used:continue
   used.add(cell);candidates.append((i,j))
   if len(candidates)>=480:break
  angles=np.linspace(0,np.pi,12,endpoint=False)
  for i,j in candidates:
   x,z=float(self.xx[j,i]),float(self.zz[j,i]);h=int(self.h[j,i])
   for a,b in sizes:
    for t in angles:
     line=ellipse(x,z,a,b,t);idx=self.idx(line)
     if idx is None:continue
     j1,i1=idx
     if np.min(d[j1,i1])<r+.25 or np.min(self.distance[j1,i1])<sep+r or np.min(self.rdist[j1,i1])<r+1.25 or not np.all(self.h[j1,i1]==h):continue
     # Complete swept surface, sampled every ~.4m along the path and across the footprint.
     fr,_=frames_from_points(line,h+1,.38);q=np.array([[f['x'],f['z']] for f in fr]);offset=np.array(disk_samples(r));sweep=(q[:,None,:]+offset[None,:,:]).reshape(-1,2)
     if self.accept(sweep,allowed,sep,h,head,kind=='boat') is None:continue
     frames,length=frames_from_points(line,h+(.87 if kind=='boat' else 1.02),speed)
     self.reserve(sweep,2.2 if kind=='boat' else 1.25)
     return {'id':kind+'_'+self.name+'_'+str(variant),'area':self.name,'kind':kind,'frames':frames,'length_m':length,'swept_samples':len(sweep),'model':('boat_'+str(variant%3) if kind=='boat' else 'city_person_'+str(variant%5)+'_0' if kind=='beach_walk' else 'bike_'+str(variant%3)+'_0'),'uses_road':allow_road}
  return None
 def festival(self):
  # Fully checked level square, strictly on non-road public-looking open surfaces.
  allowed={PAVE,GRASS};mask=np.isin(self.g,list(allowed))
  d=ndi.distance_transform_edt(mask)
  jj,ii=np.where((d>=6.5)&(self.distance>=8)&(self.rdist>=7.0))
  order=np.argsort(self.near[jj,ii]+(self.g[jj,ii]==GRASS)*6.0)
  for k in order[::2][:600]:
   i,j=ii[k],jj[k];x,z=float(self.xx[j,i]),float(self.zz[j,i]);H=int(self.h[j,i])
   for theta in (0,np.pi/2,np.pi/4,3*np.pi/4):
    u=np.array([math.cos(theta),math.sin(theta)]);v=np.array([-u[1],u[0]])
    for L,D in ((9,7),(7.5,6),(6,5)):
     a=np.array([x,z]);q=np.array([a+l*u+d*v for l in np.arange(-L,L+.2,.5) for d in np.arange(-D,D+.2,.5)])
     if self.accept(q,allowed,sep=2.4,height=H,head=5) is None:continue
     self.reserve(q,1.8)
     return {'area':self.name,'x':x,'z':z,'y':H+1.02,'u':u.tolist(),'v':v.tolist(),'half_width':L,'half_depth':D,'yaw':round(float(-math.degrees(theta)),2),'checked_samples':len(q)}
  return None

def seat_entities(w,area):
 cx,cz=AREAS[area];rad=32 if area=='aruana' else 24;desired=-1577 if area=='aruana' else -1578
 target='aruana_sollo_inspired' if area=='aruana' else 'pitu_additional_interior'
 seats=[]
 for X in range((cx-rad)//16,(cx+rad)//16+1):
  for Z in range((cz-rad)//16,(cz+rad)//16+1):
   raw=read_region_chunk(w.region(X,Z,'entities'),X,Z)
   if not raw:continue
   for e in listv(Reader(raw).root()[1],'Entities'):
    if target not in listv(e,'Tags') or get(e,'id')!='minecraft:block_display':continue
    pos=listv(e,'Pos');tr=get(e,'transformation',{});scale=listv(tr,'scale');block=get(get(e,'block_state',{}),'Name','')
    # The v2.4 actual seat cushion is white wool, 0.50 x 0.055 x 0.49 metres, at base + .52.
    if len(pos)!=3 or len(scale)!=3 or block!='minecraft:white_wool' or max(abs(a-b) for a,b in zip(scale,(.5,.055,.49)))>.015 or abs(pos[1]-(desired+.52))>.08:continue
    x,y,z=pos
    if w.get(math.floor(x),desired,math.floor(z)) not in AIR or w.get(math.floor(x),desired+1,math.floor(z)) not in AIR:continue
    q=listv(tr,'left_rotation');yaw=0
    if len(q)==4:yaw=math.degrees(2*math.atan2(q[1],q[3]))
    # Face the table, which is on the opposite side to the chair back (+local Z).
    seats.append({'area':area,'x':round(x,3),'y':desired,'z':round(z,3),'yaw':round((yaw+180)%360-180,2)})
 return sorted(seats,key=lambda s:(s['x'],s['z']))
