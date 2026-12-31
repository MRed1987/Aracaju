"""Cross-check gates, walking clearances and previous test points from the four release reports."""
import json,sys,collections
from pathlib import Path
def read(folder):
 return json.loads((Path(folder)/'residential_validation.json').read_text())
src,*old=sys.argv[1:]
assert len(old)==3
keep={tuple(t['pos']) for folder in old for t in read(folder)['test_samples']}
s=read(src)
tests={tuple(t['pos']):t for t in s['test_samples']}
used=set();visits=set();stats=collections.Counter()
for r in s['streets'].values():
 for h in r['records']:
  x,y,z=h['at'];dx,dz=h['normal']
  def p(j,i,b=0):return x-dz*j+dx*i,y+b,z+dx*j+dz*i
  w=2 if h['kind']=='fence' else 1
  assert tests[x,y,z]['expected']==h['wood']+'_fence_gate'
  assert tests[x,y,z]['state_properties']['open']=='true'
  assert tests[x,y,z]['state_properties']['facing']=={(1,0):'east',(-1,0):'west',(0,1):'south',(0,-1):'north'}[dx,dz]
  assert tuple(h['visit'][:3])==p(0,2)
  visits.add(p(0,2))
  for i in range(-2,3):
   for j in range(3):
    if i or j:assert tests[p(0,i,j)]['expected']=='air'
  parts=set(map(tuple,h['positions']))
  assert len(parts)==(13 if w==2 else 9)
  assert not parts&(used|keep)
  used.update(parts)
  for sign in (-1,1):
   if w==2:assert tests[p(sign,0)]['expected']==h['wood']+'_fence'
   assert tests[p(w*sign,0,1)]['expected'].endswith('_slab')
   assert tests[p(w*sign,-1)]['expected'].endswith('_leaves')
  stats.update(tests[q]['expected'] for q in parts)
v=s['verified_stats']
assert len(used)==v['changed_voxels'] and len(visits)==v['visits']==v['gate']+v['fence']
assert len(tests)==v['checks']==len(used)+14*len(visits)
print(v,stats)
