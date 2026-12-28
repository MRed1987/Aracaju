"""Small deterministic tests: a synthetic flat patch tests planner rejection and acceptance.
Actual world placement and official game motor checks run separately in CI."""
import unittest
from pathlib import Path
import tempfile,json
import numpy as np
from scipy import ndimage as ndi
from planner import *
import models
class Fake:
 def __init__(self,s):self.s=s
 def get(self,x,y,z):
  i=x-self.s.x0;j=z-self.s.z0
  if y>self.s.h[j,i]:return 'air'
  if self.s.g[j,i]==WATER:return 'water'
  return 'sand' if self.s.g[j,i]==SAND else 'stone'
def fixture(g):
 s=Surface.__new__(Surface);s.name='test';s.cx=s.cz=64;s.x0=s.z0=0;s.size=128;s.h=np.full((128,128),-1580,np.int16);s.g=np.full((128,128),g,np.uint8)
 s.block=np.zeros((128,128),bool);s.distance=np.full((128,128),9999.);s.reserved=s.block.copy();s.rdist=s.distance.copy();s.xx,s.zz=np.meshgrid(np.arange(128)+.5,np.arange(128)+.5);s.near=np.hypot(s.xx-64,s.zz-64);s.water_distance=s.distance.copy();s.checks=0;s.w=Fake(s);return s
class Test(unittest.TestCase):
 def test_boat(self):
  s=fixture(WATER);s.g[:,:30]=SAND;s.g[:,98:]=SAND
  r=s.circuit('boat',0);self.assertIsNotNone(r)
  self.assertGreater(r['length_m'],40);self.assertTrue(all(s.g[math.floor(f['z']),math.floor(f['x'])]==WATER for f in r['frames']))
  s=fixture(SAND);self.assertIsNone(s.circuit('boat',0))
 def test_bike(self):
  s=fixture(PAVE);s.g[:,:30]=0;s.g[:,98:]=0
  r=s.circuit('bike',0);self.assertIsNotNone(r);self.assertGreater(r['length_m'],20)
 def test_beach_and_festival(self):
  s=fixture(SAND);self.assertIsNotNone(s.place_disk({SAND},2.4));r=s.circuit('beach_walk',0);self.assertIsNotNone(r)
  self.assertIsNone(s.festival());s=fixture(PAVE);self.assertIsNotNone(s.festival())
 def test_model_resources(self):
  with tempfile.TemporaryDirectory() as d:
   g,p=models.build(d);self.assertEqual(len(g),30)
   for k,v in g.items():
    item=json.loads((Path(d)/'assets/aracaju/items'/f'coast_{k}.json').read_text());m=json.loads((Path(d)/'assets/aracaju/models/item'/f'coast_{k}.json').read_text())
    self.assertEqual(len(v),len(m['elements']));self.assertEqual(item['model']['model'],'aracaju:item/coast_'+k)
    for e in m['elements']:
     self.assertTrue(all(-16<=a<b<=32 for a,b in zip(e['from'],e['to'])))
if __name__=='__main__':unittest.main()
