"""Reconcile the 100 read-only input tiles against the verified release."""
from detect import *
src=Path(sys.argv[1])
meta=json.loads((src/'audit.json').read_text())
proof=json.loads(Path(sys.argv[2]).read_text())
published={tuple(h['entry']):h for h in proof['rooms']}
occupied=set();totals=collections.Counter();fields=set();crossed=0
for k,r in meta.items():
 with np.load(src/(k+'.npz')) as d:counts,rooms=survey(k,r,d)
 totals.update(counts)
 for room in rooms:
  fields.add(k)
  points={tuple(p) for p in room['cells']}
  door=tuple(room['entry']);h=published.pop(door)
  assert h['tile']==k and len(points)==h['area']
  cells={(x,door[1],z) for x,z in points}
  assert not occupied.intersection(cells)
  occupied.update(cells)
  crossed+=int(len({(x//16,z//16) for x,z in points})>1)
  for g in h['groups']:
   assert tuple(g['approach']) in points and tuple(g['look']) in points
assert not published and totals==proof['detection']
for sample in proof['test_samples']:
 x,y,z=sample['pos']
 if sample['label']=='fixture':assert (x,y,z) in occupied or (x,y-1,z) in occupied
assert sum(v for k,v in totals.items() if k!='doors')==totals['doors']
print(dict(tiles=len(meta),active_tiles=len(fields),cross_chunk_rooms=crossed,floor_cells=len(occupied),**totals))
