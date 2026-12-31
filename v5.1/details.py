"""Small rooftop utility tanks, wall units and sheltered entrances."""
import sys,json,collections
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter,minimum_filter,label
sys.path.insert(0,'v4.6')
from design import Tile,DIRS,FLOOR,AIR,slab
SOLID=FLOOR-{'dirt','coarse_dirt','sand','grass_block'}
def plan(k,r,data,world=None):
 x0,x1,z0,z1,y0,y1=r['bounds']
 v=data['v'];n=list(map(str,data['names']));lock=data['lock'];road=data['road'];dist=data['dist']
 a=Tile(k,{'origin':[y0,z0,x0]},dict(v=v,names=n,owner=~lock,road=road,lock=lock,public=lock,traffic=dist,walk=dist),[])
 a.records=[];a.stats=collections.Counter()
 z,x=np.indices(lock.shape);t=a.top-y0;surface=v[t,z,x]
 def mask(pred):return np.array([pred(b) for b in n])
 wall=mask(lambda b:b in SOLID)
 door=mask(lambda b:b.endswith('_door') and b!='iron_door')[v]
 glass=mask(lambda b:'glass' in b)[v].any(axis=0)
 fittings=mask(lambda b:b in ('iron_block','iron_trapdoor','iron_bars','chiseled_quartz_block','blue_concrete','blue_terracotta','cauldron','water','barrel','ladder','lightning_rod','end_rod','lodestone') or b.endswith(('_fence_gate','_wall')))[surface]
 legacy=mask(lambda b:b in ('polished_blackstone_slab','dark_prismarine_slab','daylight_detector','stone_pressure_plate'))[surface]|mask(lambda b:b in ('blue_concrete','black_concrete','iron_bars','ladder'))[v].any(axis=0)
 a.stats["legacy_marker_columns"]=int((legacy&(dist<31)).sum())
 gates=mask(lambda b:b.endswith('_fence_gate') or b in ('iron_door','iron_bars'))[v].any(axis=0)
 safe=~(lock|road)&(dist<31)&(x>12)&(z>12)&(x<179)&(z<179)
 opens=door.any(axis=0)|glass
 a.stats.update(utility_marker_columns=int((fittings&(dist<31)).sum()),gate_or_iron_columns=int((gates&(dist<31)).sum()),door_columns=int((door.any(axis=0)&(dist<31)).sum()))
 def free(u,g,w):
  p=(u+x0,g+y0,w+z0)
  return safe[w,u] and 0<=g<len(v) and v[g,w,u]==0 and p not in a.plan and (world is None or world.get(*p)=='air')
 def add(kind,site,parts,**extra):
  if not all(free(*p) for p,b,props in parts):return False
  voxels=[]
  for (u,g,w),b,props in parts:
   pos=(u+x0,g+y0,w+z0);a.plan[pos]=(b,props);voxels.append(pos)
  u,g,w=site
  a.records.append(dict(kind=kind,at=[u+x0,g+y0,w+z0],positions=voxels,**extra))
  return True
 # Reject uneven surfaces and roof components carrying earlier installations.
 usable=wall[surface]&(t>3)&(t<len(v)-5)
 ceiling=usable&(v[t-1,z,x]==0)&(v[t-2,z,x]==0)
 cand=ceiling&safe&(minimum_filter(t,5)==maximum_filter(t,5))&minimum_filter(usable,5)&maximum_filter(opens,19)&~maximum_filter(fittings,21)
 a.stats['roof_candidates']=int(cand.sum())
 used=[]
 for g in np.unique(t[cand]).tolist():
  old=mask(lambda b:b in ("blue_concrete","black_concrete","iron_bars","ladder","daylight_detector","stone_pressure_plate","polished_blackstone_slab","dark_prismarine_slab"))[v[g:g+4]].any(axis=0)
  exclusion=maximum_filter(old,23)
  cc,_=label(usable&(t==g))
  for cid in np.unique(cc[cand&(t==g)]).tolist():
   roof=cc==cid
   if roof.sum()<36 or roof.sum()>440 or (roof&maximum_filter(fittings,7)).any():continue
   if not (roof&opens).any():continue
   if (roof&maximum_filter(old,5)).any():continue
   for w,u in np.argwhere(cand&roof).tolist():
    if exclusion[w,u]:continue
    if any((u-X)**2+(w-Z)**2<24**2 for X,Z in used):continue
    if not ceiling[w:w+2,u:u+2].all():continue
    parts=[]
    for X in (u,u+1):
     for Z in (w,w+1):
      parts.extend([((X,g+1,Z),'blue_concrete',{}),((X,g+2,Z),'dark_prismarine_slab',slab())])
    parts.append(((u-1,g+1,w),'polished_andesite_slab',slab()))
    if add('tank',(u,g,w),parts):
     used.append((u,w));break
   if len(used)>=3:break
  if len(used)>=3:break
 # Find exterior walls through actual door pairs and open sky on the street side.
 taken=[];seen=set()
 for i,w,u in np.argwhere(door[:-1]&door[1:]&safe).tolist():
  if i<2 or i+5>=len(v) or not wall[v[i-1,w,u]]:continue
  for dx,dz in DIRS:
   if not dist[w+dz,u+dx]<dist[w,u]-.2 or t[w+dz,u+dx]!=i-1:continue
   if n[v[i-1,w+dz,u+dx]] not in FLOOR:continue
   if any((u-X)**2+(w-Z)**2<10**2 for X,Z in taken):continue
   def pt(j,h,s):return (u-dz*j+dx*s,i+h,w+dx*j+dz*s)
   def solid(j,h):
    X,G,Z=pt(j,h,0);return wall[v[G,Z,X]]
   def clear(j,s):
    X,G,Z=pt(j,-1,s);return t[Z,X]<=G
   placed=False
   if all(solid(j,2) and clear(j,1) and clear(j,2) for j in (-1,0,1)):
    depth=2 if all(clear(j,3) for j in (-1,0,1)) and (u+w)%3==0 else 1
    material=('brick_slab','smooth_quartz_slab','polished_granite_slab')[(u+3*w)%3]
    parts=[(pt(j,2,s),material,dict(type='top',waterlogged='false')) for j in (-1,0,1) for s in range(1,depth+1)]
    placed=add('canopy',(u,i,w),parts,normal=[dx,dz],depth=depth)
   # Keep condenser away from windows and any previously projecting blocks.
   for j in (-5,4,-4,3):
    if not all(solid(q,2) and solid(q,3) and clear(q,1) and clear(q,2) for q in (j,j+1)):continue
    X,G,Z=pt(j,2,1)
    if maximum_filter_local(fittings,Z,X,5) or any((X-A)**2+(Z-B)**2<18**2 for A,B in seen):continue
    parts=[(pt(j,2,1),'chiseled_quartz_block',{}),(pt(j+1,2,1),'smooth_quartz',{})]
    if add('ac',(u,i,w),parts,normal=[dx,dz]):
     seen.add((X,Z));placed=True;break
   if placed:taken.append((u,w));break
  if len(taken)>=6:break
 # A shallow first-storey sunshade must be anchored along its entire length.
 glazed=mask(lambda b:'glass' in b)
 windows=glazed[v]
 close_door=maximum_filter(door.any(axis=0),7)
 reserved=[(p[0]-x0,p[2]-z0) for p in a.plan]
 shades=0
 for dx,dz in DIRS:
  X=(x+dx).clip(0,191);Z=(z+dz).clip(0,191)
  ground=t[Z,X];i=ground.clip(0,len(v)-9)
  rows=safe&(ground==i)&(i>1)&(dist[Z,X]<dist-.3)&~close_door
  rows &= (wall[surface[Z,X]]|mask(lambda b:b in FLOOR)[surface[Z,X]])&windows[i+2,z,x]
  # Test each window as a whole; preserve adjacent awnings and vents.
  for w,u in np.argwhere(rows).tolist():
   g=int(i[w,u]);tx,tz=abs(dz),abs(dx)
   if windows[g+2,w-tz,u-tx]:continue
   length=1
   while length<6 and windows[g+2,w+length*tz,u+length*tx]:length+=1
   if length<2 or length>5:continue
   level=g+3
   while level<=g+5 and windows[level,w,u]:level+=1
   if level>g+5:continue
   line=[(u+tx*j,w+tz*j) for j in range(length)]
   if not all(rows[W,U] and i[W,U]==g and wall[v[level,W,U]] and windows[level-1,W,U] and t[W+2*dz,U+2*dx]<=g and t[W,U]>level for U,W in line):continue
   if any((u-A)**2+(w-B)**2<10**2 for A,B in reserved):continue
   material=('brick_slab','smooth_quartz_slab','cut_sandstone_slab')[(u+w)%3]
   parts=[((U+dx,level,W+dz),material,dict(type='top',waterlogged='false')) for U,W in line]
   if add('shade',(u,g+1,w),parts,normal=[dx,dz]):
    shades+=1;reserved.extend(line)
   if shades>=5:break
  if shades>=5:break
 return a
def maximum_filter_local(mask,z,x,r):
 return mask[z-r:z+r+1,x-r:x+r+1].any()
if __name__=='__main__':
 root=Path(sys.argv[1]);counts=collections.Counter()
 for k,r in json.loads((root/'audit.json').read_text()).items():
  with np.load(root/(k+'.npz')) as d:a=plan(k,r,d)
  c=collections.Counter(h['kind'] for h in a.records)
  print(k,r['street'],dict(c));counts.update(c);counts.update(a.stats)
 print(counts)
