"""Street-facing paint and flowering strips in open grass. All distances in blocks."""
import sys,json,collections,math
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter,label,find_objects,distance_transform_edt
sys.path.insert(0,'v4.6')
from design import Tile,NEUTRAL,FLOOR,AIR,DIRS
PAINT=[('smooth_sandstone','terracotta'),('white_terracotta','cyan_terracotta'),('white_concrete','yellow_terracotta'),('smooth_sandstone','light_blue_terracotta'),('white_concrete','terracotta'),('light_blue_terracotta','smooth_quartz')]
FLOWERS=[('orange_tulip','oxeye_daisy'),('red_tulip','dandelion'),('pink_tulip','allium'),('cornflower','oxeye_daisy')]
def plan(k,r,d,world=None):
 x0,x1,z0,z1,y0,y1=r['bounds'];v=d['v'];n=list(map(str,d['names']));lock=d['lock'];road=d['road'];dist=d['dist']
 a=Tile(k,{'origin':[y0,z0,x0]},dict(v=v,names=n,owner=~lock,road=road,lock=lock,public=lock,traffic=dist,walk=dist),[])
 a.records=[];a.stats=collections.Counter()
 zz,xx=np.indices(lock.shape);top=a.top-y0;surface=v[top,zz,xx]
 def flags(test):return np.array([test(s) for s in n])
 door=flags(lambda s:s.endswith('_door'))[v].any(axis=0)
 glass=flags(lambda s:'glass' in s)[v].any(axis=0)
 green=flags(lambda s:s.endswith(('_leaves','_tulip','_sapling')) or s in ('poppy','allium','cornflower','dandelion','oxeye_daisy'))[v].any(axis=0)
 usable=(xx>=16)&(xx<176)&(zz>=16)&(zz<176)&(dist<23)&(dist>=5)&~lock&~road
 flat=flags(lambda s:s in FLOOR)[surface]
 bare=flags(lambda s:s in ('grass_block','dirt'))[surface]
 neutral=flags(lambda s:s in NEUTRAL|{'stone_bricks'})
 wall=flags(lambda s:s in FLOOR or 'glass' in s or s.endswith(('_terracotta','_concrete','_bricks')))
 window=flags(lambda s:'glass' in s or s.endswith('_door'))
 air=flags(lambda s:s in AIR)
 a.stats.update(door_columns=int((door&(dist<23)).sum()),window_columns=int((glass&(dist<23)).sum()),open_soil=int((bare&usable).sum()),existing_plant_columns=int((green&(dist<23)).sum()))
 def exact(x,y,z):
  return world.get(x+x0,y+y0,z+z0) if world else n[v[y,z,x]]
 def add(record,ls):
  for x,y,z,block in ls:
   p=(x0+x,y0+y,z0+z)
   assert p not in a.plan and usable[z,x]
   a.plan[p]=(block,{})
  record['blocks']=len(ls);a.records.append(record)
 # Follow a single straight wall line seen from below the windows.
 claimed=set();paints={}
 for dx,dz in DIRS:
  X=xx+dx;Z=zz+dz;X=X.clip(0,191);Z=Z.clip(0,191)
  ground=top[Z,X];i=ground.clip(0,len(v)-9)
  fronts=usable&(ground==i)&(ground>1)&(top>=ground+3)&(dist[Z,X]<dist-.25)&(flat[Z,X]|bare[Z,X])
  fronts &=wall[v[i+1,zz,xx]]&wall[v[i+2,zz,xx]]&wall[v[i+3,zz,xx]]
  fronts &=neutral[v[i+1,zz,xx]]|neutral[v[i+2,zz,xx]]
  for g in np.unique(i[fronts]).tolist():
   mask=fronts&(i==g)
   structure=np.zeros((3,3),int);structure[:,1]=1 if dx else 0
   if dz:structure[1,:]=1
   labs,num=label(mask,structure)
   for section in find_objects(labs):
    z,x=section[0].start,section[1].start
    length=max(section[0].stop-z,section[1].stop-x)
    if not 3<=length<=20:continue
    line=[(x+j*abs(dz),z+j*abs(dx)) for j in range(length)]
    if any((u,w) in claimed for u,w in line):continue
    # Require a nearby opening in the same facade plane.
    if not any(window[v[g+1:g+5,z+j*abs(dx),x+j*abs(dz)]].any() for j in range(-3,length+3)):continue
    base,accent=next((color for (ax,az,ddx,ddz),color in paints.items() if (ddx,ddz)==(dx,dz) and abs(ax-x)+abs(az-z)<=6),PAINT[(x0+x+3*(z0+z)+int(k))%len(PAINT)])
    ls=[]
    for u,w in line:
     for h in range(1,5):
      old=n[v[g+h,w,u]]
      if not neutral[v[g+h,w,u]] or not wall[v[g+h+1,w,u]] or not air[v[g+h,w+dz,u+dx]]:continue
      block=accent if h==1 else base
      if old!=block:ls.append((u,g+h,w,block))
    if len(ls)<5:continue
    for u,w in line:paints[u,w,dx,dz]=(base,accent)
    claimed.update(line)
    add(dict(kind='facade',at=[x0+x,y0+g+1,z0+z],normal=[dx,dz],length=length,paint=[base,accent]),ls)
 # Restrict flowers to level soil with open sky, no existing flower or tree nearby.
 screen=maximum_filter(door|green,size=9)
 soil=bare&usable&~screen&(dist<16)&(top>1)&(top<len(v)-4)
 near=distance_transform_edt(~(glass|door))
 soil &=near<14
 blocked=np.zeros_like(soil)
 for z,x in zip(*np.where(soil)):
  z=int(z);x=int(x)
  if blocked[z,x]:continue
  g=int(top[z,x])
  choices=[]
  for dx,dz in ((1,0),(0,1),(1,1),(1,-1)):
   line=[]
   for j in range(5):
    u=x+j*dx;w=z+j*dz
    if not soil[w,u] or blocked[w,u] or top[w,u]!=g or exact(u,g+1,w)!='air':break
    line.append((u,w))
   if len(line)>=3:choices.append(line)
  if not choices:continue
  strip=max(choices,key=len);pair=FLOWERS[(x+z+int(k))%4]
  for u,w in strip:blocked[w-6:w+7,u-6:u+7]=True
  add(dict(kind='flowers',at=[x0+x,y0+g+1,z0+z],pair=pair),[(u,g+1,w,pair[j%2]) for j,(u,w) in enumerate(strip)])
 return a
