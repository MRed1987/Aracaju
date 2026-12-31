"""Cross-check every reported placement against the original v4.9 extracts."""
import numpy as np
from pathlib import Path
import collections,json,sys
from scipy.ndimage import maximum_filter
sys.path.insert(0,'v4.6')
from design import NEUTRAL
source=Path(sys.argv[1])
report=json.loads(Path(sys.argv[2]).read_text())
meta=json.loads((source/'audit.json').read_text())
tests=collections.defaultdict(list);counts=collections.Counter();positions=set()
for t in report['test_samples']:tests[t['site']].append(t)
for key,info in meta.items():
 x0,_,z0,_,y0,_=info['bounds']
 with np.load(source/(key+'.npz')) as d:
  v=d['v'];n=d['names'];protected=d['lock']|d['road']
  doors=np.array([b.endswith('_door') for b in n])[v].any(axis=0)
  nearby=maximum_filter(doors,size=9)
  for t in tests[key]:
   x,y,z=t['pos'];u=x-x0;w=z-z0;i=y-y0
   assert not protected[w,u] and tuple(t['pos']) not in positions
   positions.add(tuple(t['pos']))
   prior=n[v[i,w,u]]
   kind=t['label'];counts[kind]+=1
   if kind=='viewpoint':
    assert prior=='air'
   elif kind=='flower':
    assert not nearby[w,u] and n[v[i-1,w,u]] in ('grass_block','dirt')
    assert set(n[v[i:,w,u]])=={'air'}
   else:
    assert kind=='facade' and prior in NEUTRAL|{'stone_bricks'} and prior!=t['expected']
    assert any(not np.any(v[i:,w+dz,u+dx]) for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))
assert counts['flower']+counts['facade']==report['verified_stats']['changed_voxels']
print(counts)
