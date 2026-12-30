"""Use room geometry and real air only, with an open route to each seat."""
from detect import *
from design import Tile,props_stair,FACING,lantern,slab
from scipy.ndimage import distance_transform_edt
def arrange(tile,r,world):
 x,y,z=r['entry'];room=set(map(tuple,r['cells']))
 xs,zs=zip(*room);x0=min(xs)-2;z0=min(zs)-2
 r['bounds']=[min(xs)-1,min(zs)-1,max(xs)+2,max(zs)+2]
 r['floor']=y-1
 inside=np.zeros((max(zs)-z0+3,max(xs)-x0+3),bool)
 for u,v in room:inside[v-z0,u-x0]=True
 def idx(p):return p[1]-z0,p[0]-x0
 start=(x,z);dist=distance_transform_edt(inside)
 available={p for p in room if abs(p[0]-x)+abs(p[1]-z)>2 and all(world.get(p[0],Y,p[1]) in AIR-{'light'} for Y in (y,y+1))}
 walk=inside.copy();walk[idx(start)]=True
 seed=(x*73+z*131)%97;wood=['birch','oak','spruce','dark_oak'][seed%4]
 groups=[];placements={}
 keys=['reading','seating','table','shelves']
 if seed%2:keys[:2]=keys[1::-1]
 for kind in keys[:min(4,1+len(available)//36)]:
  options=[]
  for u,v in sorted(available):
   for dx,dz in DIRS:
    p=(u,v);q=(u+dx,v+dz);s=(u-dz,v+dx);a=(u-2*dz,v+2*dx);b=(u+dx-dz,v+dz+dx)
    cells={p,q,s}
    if not cells<=available or not {a,b}<=available:continue
    score=abs(dist[idx(p)]-1)+abs(dist[idx(q)]-1)+abs(dist[idx(s)]-2)
    if kind=='table':score=abs(dist[idx(p)]-3)
    options.append((score,(u*131+v*37+seed)%101,p,q,s,a,b,dx,dz))
  for _,__,p,q,s,a,b,dx,dz in sorted(options):
   nxt=walk.copy()
   for pt in (p,q,s):nxt[idx(pt)]=False
   if label(nxt)[1]!=1:continue
   def put(pt,block,props=None,h=0):
    pos=(pt[0],y+h,pt[1]);assert pos not in placements
    placements[pos]=(block,props or {})
   def chair(pt,f):put(pt,wood+'_stairs',props_stair(FACING[f]))
   if kind=='reading':
    put(p,wood+'_planks');put(p,'lantern',lantern(),1);put(q,'bookshelf');chair(s,(-dz,dx))
   elif kind=='seating':
    chair(p,(dz,-dx));chair(q,(dz,-dx));put(s,wood+'_slab',slab())
   elif kind=='table':
    put(p,wood+'_planks');chair(q,(dx,dz));chair(s,(-dz,dx))
   else:
    put(p,'bookshelf');put(p,'bookshelf',h=1);put(q,'bookshelf');put(s,wood+'_slab',slab())
   walk=nxt;groups.append(dict(kind=kind,approach=a,look=s))
   for u,v in (p,q,s,a,b):
    available.discard((u,v))
    for du,dv in DIRS:available.discard((u+du,v+dv))
   break
 assert label(walk)[1]==1 and all(walk[idx(g['approach'])] for g in groups)
 assert not set(tile.plan).intersection(placements)
 tile.plan.update(placements);r['groups']=groups
 return placements
def make_tile(k,r,d):
 x,_,z,_,y,_=r['bounds'];lock=d['lock']
 info={'origin':[y,z,x]}
 return Tile(k,info,dict(v=d['v'],names=d['names'],owner=~lock,road=lock,lock=lock,public=lock,traffic=~lock,walk=~lock),[])
