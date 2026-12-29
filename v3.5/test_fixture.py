import tempfile,math,json
from pathlib import Path
from planner import *
from models import Library
import build
def run():
 with tempfile.TemporaryDirectory() as d:
  l=Library(Path(d));assert 'mangrove_shallows' in l.geo and 'goal_full' in l.geo and 'lines_soccer' in l.geo
  assert len(list((Path(d)/'assets/aracaju/items').glob('*.json')))==len(l.geo)
  assert len(l.geo)>=25
  for n,m in l.geo.items():
   for p in m['parts']:assert all(a<b for a,b in zip(p['from'],p['to']))
   for y in (0,90):assert volumes(n,[10.5,-1500,20.5],y)
  cells=volumes('lines_soccer',[0.,-1500.,0.],35,[8*40,8,8*70]);assert 100<len(cells)<3000
  assert shape(Polygon([(0,0),(20,0),(20,40),(0,40)]))[3:]==(20.,40.)
  # Actual block-state fixture: real small plants alter only air and WORLD_SURFACE.
  y=-1568;sy=y//16
  sec={'Y':T(1,sy),'block_states':T(10,{'palette':T(9,(10,[state('air')]))}),'biomes':T(10,{'palette':T(9,(8,['minecraft:plains']))})}
  raw=encode('',{'DataVersion':T(3,4189),'yPos':T(3,-127),'sections':T(9,(10,[sec])),'Heightmaps':T(10,{'WORLD_SURFACE':T(12,pack_longs(np.zeros(256,dtype=int),12)),'MOTION_BLOCKING':T(12,pack_longs(np.zeros(256,dtype=int),12))})})
  c=Chunk(raw);c.set(3,y,4,'grass_block');c.set(3,y+1,4,'fern')
  raw2=build.save_plants(c,[{'x':3,'y':y+1,'z':4}]);c2=Chunk(raw2)
  assert c2.get(3,y,4)=='grass_block' and c2.get(3,y+1,4)=='fern'
  assert get(get(c2.d,'Heightmaps'),'MOTION_BLOCKING')==get(get(Reader(raw).root()[1],'Heightmaps'),'MOTION_BLOCKING')
  write(Path(d)/'numpy.json',{'coordinates':[np.int64(12),np.float64(3.2)]})
  print('PASS original model assets, scaled field geometry, exact real-plant and heightmap checks')
if __name__=='__main__':run()
