"""Fit open garden gates on level lawns with an unobstructed approach."""
import sys,json,collections
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter,minimum_filter
sys.path.insert(0,'v4.6')
from design import Tile,FLOOR,DIRS,FACING
styles=[('dark_oak','smooth_sandstone','cut_sandstone_slab','azalea_leaves','poppy'),
 ('acacia','white_concrete','smooth_quartz_slab','flowering_azalea_leaves','cornflower'),
 ('spruce','bricks','brick_slab','oak_leaves','oxeye_daisy')]
def plan(k,r,data,keep,world=None):
 x0,x1,z0,z1,y0,y1=r['bounds'];v=data['v'];n=list(map(str,data['names']));lock=data['lock'];road=data['road'];dist=data['dist']
 a=Tile(k,{'origin':[y0,z0,x0]},dict(v=v,names=n,owner=~lock,road=road,lock=lock,public=lock,traffic=dist,walk=dist),[])
 a.records=[];a.stats=collections.Counter()
 z,x=np.indices(lock.shape);t=a.top-y0
 def flags(fn):return np.array([fn(b) for b in n])
 glass=flags(lambda b:'glass' in b)[v].any(axis=0)
 safe=~(lock|road)&(dist<36)&(x>7)&(z>7)&(x<184)&(z<184)
 existing=flags(lambda b:b.endswith(('_door','_gate','_fence','_wall','_leaves','_log','_tulip','_sapling')) or b in ('iron_bars','fern','oxeye_daisy','dandelion','poppy','allium','cornflower','azalea','flowering_azalea'))[v].any(axis=0)
 grass=flags(lambda b:b=='grass_block')[v[t,z,x]]
 lawn=minimum_filter(grass&safe,3)&~maximum_filter(existing,9)&maximum_filter(glass,25)
 lawn&=(maximum_filter(t,3)==minimum_filter(t,3))&(t>0)&(t<len(v)-5)
 a.stats['centres']=int(lawn.sum())
 used=[];get=world.get if world else a.get
 broad=minimum_filter(grass&safe,5)&(maximum_filter(t,5)==minimum_filter(t,5))
 for w,u in sorted(np.argwhere(lawn).tolist(),key=lambda p:(not broad[tuple(p)],dist[tuple(p)])):
  if any((u-X)**2+(w-Z)**2<16**2 for X,Z in used):continue
  y=int(a.top[w,u])+1
  for dx,dz in sorted(DIRS,key=lambda d:dist[w+d[1],u+d[0]]):
   if dist[w+dz,u+dx]>=dist[w,u]-.25:continue
   def p(j,s,h=0):return x0+u-dz*j+dx*s,y+h,z0+w+dx*j+dz*s
   def clear(j,s):
    X,Y,Z=p(j,s)
    return not (lock[Z-z0,X-x0] or road[Z-z0,X-x0]) and get(*p(j,s,-1)) in FLOOR and all(get(*p(j,s,h))=='air' for h in range(3))
   if not all(clear(0,s) for s in range(-1,4)):continue
   wide=all(grass[w+dx*j+dz*s,u-dz*j+dx*s] and safe[w+dx*j+dz*s,u-dz*j+dx*s] and clear(j,s) for j in (-2,2) for s in (-1,0,1))
   if wide and not all(clear(j,2) for j in (-1,1)):continue
   width=2 if wide else 1
   wood,pier,cap,leaf,flower=styles[(u+w+int(k))%3]
   parts={p(0,1):(wood+'_fence_gate',dict(facing=FACING[dx,dz],open='true',powered='false',in_wall='false'))}
   for sign in (-1,1):
    j=sign*width
    parts[p(j,1)]=(pier,{})
    parts[p(j,1,1)]=(cap,dict(type='bottom',waterlogged='false'))
    parts[p(j,0)]=(leaf,dict(distance='7',persistent='true',waterlogged='false'))
    parts[p(j,-1)]=(flower,{})
    if wide:
     props=dict(east='false',west='false',north='false',south='false',waterlogged='false')
     props[FACING[-dz,dx]]=props[FACING[dz,-dx]]='true'
     parts[p(sign,1)]=(wood+'_fence',props)
     parts[p(sign,0)]=(flower,{})
   if any(q in keep or get(*q)!='air' for q in parts):continue
   a.plan.update(parts);used.append((u,w))
   a.records.append(dict(kind='fence' if wide else 'gate',at=p(0,1),normal=[dx,dz],positions=list(parts),lane=[p(0,s) for s in (-1,0,2,3)],wood=wood))
   break
  if len(used)>=3:break
 return a
