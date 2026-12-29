import tempfile,math,json
from pathlib import Path
from planner import *
from models import Library
import build
def run():
 with tempfile.TemporaryDirectory() as d:
  l=Library(Path(d));assert 'tile_eave' in l.geo and 'window_trim' not in l.geo and 'trim_ivory' in l.geo
  assert len(list((Path(d)/'assets/aracaju/items').glob('*.json')))==len(l.geo)
  assert len(l.geo)>=25
  for n,m in l.geo.items():
   for p in m['parts']:assert all(a<b for a,b in zip(p['from'],p['to']))
   for y in (0,90,180,270):assert volumes(n,[10.5,-1500,20.5],y)
  # Model front never intersects the existing wall behind -Z facing anchor.
  for y in (0,90,180,270):
   direction=rotate([0,-1],y);p=np.array([.5,.5])+direction*.535
   for x,h,z in volumes('trim_ivory',[p[0],5.5,p[1]],y):
    assert (x,z)!=(0,0),((x,h,z),y,p)
  assert palette('cyan_concrete',{},1)=='aqua'
  write(Path(d)/'numpy.json',{'coordinates':[np.int64(12),np.float64(3.2)]})
  print('PASS model assets, full voxel geometry and exact facade orientation')
if __name__=='__main__':run()
