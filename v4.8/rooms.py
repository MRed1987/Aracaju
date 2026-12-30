"""Fit only clear ground-floor rooms accessible through a saved double-height door."""
import sys
sys.path.insert(0,'v4.6')
from design import *
class Ground(House):
 def access(self,y,w):
  return w,{int(label(w)[0][self.entry])}
 def inspect(self):
  doors=np.argwhere(np.isin(self.v,[j for j,n in enumerate(self.names) if n.endswith('_door')])&self.m)
  if len(doors)!=2 or not np.array_equal(doors[0]+[1,0,0],doors[1]):return 'ambiguous_door'
  i,z,x=map(int,doors[0]);self.entry=(z,x);self.g=i+self.y0-1;self.floors=[self.g];self.roof=int(np.median(self.top[self.m]))
  self.info={'entry':[self.x0+x,self.g+1,self.z0+z],'roof_median':self.roof,'ground':self.g}
  core=binary_erosion(self.m,iterations=2)
  existing=collections.Counter(str(s) for s in np.array(self.names)[self.v[i:i+2][:,core].ravel()] if s not in AIR)
  self.info['core_blocks']=dict(existing)
  if existing:return 'retain_existing_core'
  walk=self.walkmap(self.g)
  if not walk[self.entry]:return 'door_floor_unverified'
  ll,_=label(walk)
  through=ll==ll[self.entry]
  if (through&(self.owner==0)&(self.top<=self.g+2)).sum()<4:return 'outside_access_unverified'
  inside=core&through&(self.top>=self.g+3)
  self.info['accessible_core']=int(inside.sum())
  if inside.sum()<25:return 'insufficient_covered_floor'
  # Preserve possible wall-side fixtures, outside wall, and distance to pedestrian routes.
  unusual=np.isin(self.v[i:i+2],[j for j,n in enumerate(self.names) if n.endswith(('_stairs','_slab','_wool','_fence','_trapdoor')) or n in ('cauldron','lantern')]).any(axis=0)
  u=self.z0-self.t.z0;v=self.x0-self.t.x0
  self.allowed &= inside&~binary_dilation(unusual,iterations=2)&(self.t.walk[u:u+self.m.shape[0],v:v+self.m.shape[1]]>2)
  self.furnish()
  if not self.groups:return 'no_safe_group'
  assert self.door is None and not self.facades
  active=walk.copy()
  for X,Y,Z in self.plan:
   assert self.get(X,Y,Z) in AIR and self.t.world.get(X,Y,Z) in AIR-{'light'}
   active[self.idx(X,Z)]=False
  after=label(active)[0]
  assert all(after[self.idx(*p)]==after[self.entry] for g in self.groups for p in g['bypass'])
  self.test(tuple(self.info['entry']),'existing entry')
  return 'furnished'
def fit(k,r,data,e,world):
 t=Tile(k,r,data,e);t.world=world
 h=Ground(t,r['records'][0]);h.info={}
 result=h.inspect()
 t.finding=dict(h.info,result=result)
 if result=='furnished':
  t.houses=[h.summary()];t.plan=h.plan;t.beds=h.beds;t.samples=h.samples
 else:t.rejections[result]+=1
 return t
if __name__=='__main__':
 import json
 from pathlib import Path
 p=Path(sys.argv[1])
 for k,r in json.loads((p/'audit.json').read_text()).items():
  lights=set(map(tuple,r['lights']))
  class W:
   def get(self,*pt):return 'light' if pt in lights else 'air'
  a=fit(k,r,np.load(p/(k+'.npz')),json.loads((p/(k+'_entities.json')).read_text()),W())
  print(k,a.finding['result'],len(a.plan),len(a.beds))
