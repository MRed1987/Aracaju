"""Reconcile reported changes against both input surveys and earlier tour points."""
import sys,json,collections,numpy as np
from pathlib import Path
src,drive,folder,old50,old51=map(Path,sys.argv[1:])
report=json.loads((folder/'residential_validation.json').read_text())
keep={tuple(t['pos']) for p in [old50,old51] for t in json.loads((p/'residential_validation.json').read_text())['test_samples']}
changed=set();stats=collections.Counter()
tested={tuple(t['pos']):t['expected'] for t in report['test_samples']}
for k,r in report['streets'].items():
 if not r['records']:continue
 root=drive if k.startswith('d') else src
 with np.load(root/(k+'.npz')) as file:d=dict(file)
 x0,_,z0,_,y0,_=r['bounds']
 def get(x,y,z):return str(d['names'][d['v'][y-y0,z-z0,x-x0]])
 for h in r['records']:
  kind=h['kind'];stats[kind]+=1
  X,Y,Z=h['at']
  if kind=='carport':
   assert len(set(map(tuple,h['lane'])))==18
   for x,y,z in h['lane']:
    for i in range(3):assert tested[x,y+i,z]=='air' and get(x,y+i,z)=='air'
   assert len(h['positions'])==37
  if kind in ('porch','threshold','frame'):
   assert get(X,Y,Z).endswith('_door') and get(X,Y+1,Z).endswith('_door')
   stats['surrounds']+=int(h['framed'])
  if kind=='garden':assert get(X,Y-1,Z)=='grass_block'
  for x,y,z in h['positions']:
   p=x,y,z
   assert not d['road'][z-z0,x-x0] and not d['lock'][z-z0,x-x0]
   assert p not in changed and p not in keep
   changed.add(p);old=get(*p)
   assert old!=tested[p]
   if old=='air':stats['added']+=1
   elif y==Y-1:
    assert kind in ('porch','threshold')
    assert all(tested[x,y+i,z] in ('air','light') for i in (1,2))
    stats['paving']+=1
   else:
    assert h.get('framed') and not old.endswith(('_door','_pane','glass'))
    stats['wall']+=1
assert len(changed)==report['verified_stats']['changed_voxels']
print(stats)
