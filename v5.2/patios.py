"""Small paved porches and plantings on open garden ground."""
import sys,json,collections
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter,minimum_filter
sys.path.insert(0,'v4.6')
from design import Tile,FLOOR,AIR,DIRS
PAVING={'stone_bricks','smooth_stone','polished_andesite','andesite','cracked_stone_bricks','cobblestone','stone'}
PALETTES=[('smooth_sandstone','terracotta','brick_slab'),('polished_diorite','cyan_terracotta','smooth_quartz_slab'),('smooth_quartz','light_blue_terracotta','cut_sandstone_slab')]
def plan(k,r,data,keep,world=None):
 x0,x1,z0,z1,y0,y1=r['bounds'];v=data['v'];n=list(map(str,data['names']));lock=data['lock'];road=data['road'];dist=data['dist']
 a=Tile(k,{'origin':[y0,z0,x0]},dict(v=v,names=n,owner=~lock,road=road,lock=lock,public=lock,traffic=dist,walk=dist),[])
 a.records=[];a.stats=collections.Counter()
 z,x=np.indices(lock.shape);t=a.top-y0
 def flags(fn):return np.array([fn(b) for b in n])
 wall=flags(lambda b:b in FLOOR-{'grass_block','dirt','coarse_dirt','sand'} or b.endswith(('_concrete','_terracotta','_bricks')))
 door=flags(lambda b:b.endswith('_door'))[v]
 glass=flags(lambda b:'glass' in b)[v].any(axis=0)
 safe=~(lock|road)&(dist<35)&(x>9)&(z>9)&(x<182)&(z<182)
 def pos(u,g,w):return (x0+u,y0+g,z0+w)
 def free(u,g,w):
  p=pos(u,g,w)
  return safe[w,u] and p not in a.plan and p not in keep and v[g,w,u]==0 and (world is None or world.get(*p)=='air')
 def add(kind,site,normal,parts,**extra):
  positions=[]
  for (u,g,w),b,props in parts:
   p=pos(u,g,w)
   assert safe[w,u] and p not in keep and p not in a.plan
   a.plan[p]=(b,props);positions.append(p)
  a.records.append(dict(kind=kind,at=pos(*site),normal=normal,positions=positions,**extra))
 used=[]
 for i,w,u in np.argwhere(door[1:]&door[:-1]&safe).tolist():
  if i<2 or i+5>=len(v) or not wall[v[i-1,w,u]]:continue
  if any((u-X)**2+(w-Z)**2<8**2 for X,Z in used):continue
  for dx,dz in sorted(DIRS,key=lambda d:dist[w+d[1],u+d[0]]):
   def pt(j,s,h):return u-dz*j+dx*s,i+h,w+dx*j+dz*s
   def material(p):return n[v[p[1],p[2],p[0]]]
   if dist[w+dz,u+dx]>=dist[w,u]-.15:continue
   if not all(t[w+dz*s,u+dx*s]==i-1 and material(pt(0,s,-1)) in PAVING for s in (1,2,3)):continue
   a.stats['paved_approaches']+=1
   base,edge,roof=PALETTES[(u+w+int(k))%3]
   patio=[(j,s) for s in (1,2) for j in (-1,0,1)]
   def accepts(j,s):
    X,G,Z=pt(j,s,-1)
    return safe[Z,X] and t[Z,X]==G and material((X,G,Z)) in PAVING and pos(X,G,Z) not in keep and pos(X,G,Z) not in a.plan
   full=all(accepts(j,s) and free(*pt(j,s,2)) for j,s in patio) and all(wall[v[i+2,w+dx*j,u-dz*j]] for j in (-1,0,1))
   landing=[(-1,1),(0,1),(1,1),(0,2)]
   parts=[];kind='frame'
   if full:
    parts=[(pt(j,s,-1),edge if j and s==2 else base,{}) for j,s in patio]
    parts.extend((pt(j,s,2),roof,dict(type='top',waterlogged='false')) for j,s in patio)
    kind='porch'
   elif all(accepts(j,s) for j,s in landing) and all(material(pt(j,0,0)) in FLOOR or wall[v[i+2,w+dx*j,u-dz*j]] for j in (-1,1)):
    parts=[(pt(j,s,-1),edge if j else base,{}) for j,s in landing]
    kind='threshold'
   # Complete U-shaped surround. Skip partially glazed or previously detailed bays.
   frame=[pt(j,0,h) for j in (-1,1) for h in range(3)]+[pt(0,0,2)]
   if all(material(q) in PAVING|{'white_concrete','light_gray_concrete','white_terracotta'} and material(q) not in (base,edge) and safe[q[2],q[0]] and pos(*q) not in keep and pos(*q) not in a.plan and t[q[2]+dz,q[0]+dx]==i-1 and wall[v[i+3,q[2],q[0]]] for q in frame):
    parts.extend((q,edge if q[1]==i else base,{}) for q in frame)
   if not parts:continue
   add(kind,(u,i,w),[dx,dz],parts,framed=any(q in frame for q,_,_ in parts))
   used.append((u,w));break
 # Locate a garden-sized gap near windows. Stay off paved surfaces, routes and flower beds.
 grass=flags(lambda b:b=='grass_block')[v[t,z,x]]
 existing=flags(lambda b:b.endswith(('_leaves','_log','_tulip','_sapling')) or b in ('fern','oxeye_daisy','dandelion','poppy','allium','cornflower','azalea','flowering_azalea'))[v].any(axis=0)
 lawn=minimum_filter(grass&safe,3)&~maximum_filter(existing|door.any(axis=0),9)&maximum_filter(glass,23)
 lawn&=(maximum_filter(t,3)==minimum_filter(t,3))&(t>0)&(t<len(v)-8)
 a.stats['lawn_centres']=int(lawn.sum())
 for w,u in np.argwhere(lawn).tolist():
  if any((u-X)**2+(w-Z)**2<14**2 for X,Z in used):continue
  g=int(t[w,u])
  if not all(free(u+j,g+h,w+s) for j in range(-2,3) for s in range(-2,3) for h in range(1,7)):continue
  timber,leaves=[('jungle_log','jungle_leaves'),('acacia_log','acacia_leaves'),('oak_log','flowering_azalea_leaves')][(u+w)%3]
  parts=[((u,g+h,w),timber,{'axis':'y'}) for h in range(1,5)]
  for h,rad in ((4,2),(5,1),(6,0)):
   for j in range(-rad,rad+1):
    for s in range(-rad,rad+1):
     if h==4 and (abs(j)+abs(s)>3 or (j==0 and s==0)):continue
     props=dict(distance=str(abs(j)+abs(s)+h-4),persistent='true',waterlogged='false')
     parts.append(((u+j,g+h,w+s),leaves,props))
  add('garden',(u,g+1,w),[1,0],parts)
  used.append((u,w))
  if sum(h['kind']=='garden' for h in a.records)>=2:break
 return a
if __name__=='__main__':
 root=Path(sys.argv[1]);counts=collections.Counter()
 for k,r in json.loads((root/'audit.json').read_text()).items():
  with np.load(root/(k+'.npz')) as d:a=plan(k,r,d,set())
  c=collections.Counter(h['kind'] for h in a.records)
  if c:print(k,r['street'],dict(c))
  counts.update(c);counts.update(a.stats)
 print(counts)
