"""Cross-check placements against v5.0 and reproduce the capped-tank regression."""
from details import *
src,report,old=map(Path,sys.argv[1:4])
items=json.loads(report.read_text());prior=json.loads(old.read_text())
protected={tuple(t['pos']) for t in prior['test_samples']}
changed=set();totals=collections.Counter()
for k,r in items['streets'].items():
 with np.load(src/(k+'.npz')) as file:d=dict(file)
 x0,_,z0,_,y0,_=r['bounds']
 n=d['names'].tolist();v=d['v']
 for h in r['records']:
  kind=h['kind'];totals[kind]+=1
  for x,y,z in h['positions']:
   assert (x,y,z) not in changed|protected
   changed.add((x,y,z))
   w,u,i=z-z0,x-x0,y-y0
   assert not (d['lock'][w,u] or d['road'][w,u]) and n[v[i,w,u]]=='air'
   if kind=='tank':
    g=h['at'][1]-y0
    assert n[v[g,w,u]] in SOLID
   else:
    dx,dz=h['normal']
    assert n[v[i,w-dz,u-dx]] in SOLID
    for j in (h['at'][1]-y0,h['at'][1]+1-y0):
     assert n[v[j,w,u]]=='air' and j<i
  if kind=='tank':
   x,y,z=h['at'];i,w,u=y-y0,z-z0,x-x0
   assert 'tank' in [p['kind'] for p in plan(k,r,d).records]
   for tank in ('blue_concrete','black_concrete'):
    trial=d.copy();trial['v']=v.copy();trial['names']=np.array(n+[tank,'polished_blackstone_slab'])
    trial['v'][i+1:i+3,w,u]=[len(n),len(n)+1]
    assert not any(p['kind']=='tank' and abs(p['at'][0]-x)<=11 and abs(p['at'][2]-z)<=11 for p in plan(k,r,trial).records)
assert changed=={tuple(t['pos']) for t in items['test_samples'] if t['label'] in totals}
print('Verified',len(changed),totals)
