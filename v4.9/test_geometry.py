"""Small deterministic positive and negative controls for the room detector."""
from layout import *
from unittest import TestCase,main
class Empty:
 def get(self,*p):return 'air'
class Geometry(TestCase):
 def setUp(self):
  self.r={'bounds':[-32,32,-32,32,-1580,-1564]}
  v=np.zeros((16,64,64),dtype=np.uint8)
  v[1]=1
  v[2:5,27:38,27:38]=1
  v[2:4,28:37,28:37]=0
  v[2:4,27,32]=2
  v[3,37,33]=3
  self.v=v
  self.d=dict(v=v,names=['air','stone_bricks','oak_door','glass','oak_stairs'],lock=np.zeros((64,64),bool))
 def scan(self):return survey('control',self.r,self.d,8)[1]
 def test_four_chunks(self):
  room,=self.scan()
  self.assertEqual(len(room['cells']),81)
  self.assertEqual(len({(x//16,z//16) for x,z in room['cells']}),4)
  t=make_tile('control',self.r,self.d)
  plan=arrange(t,room,Empty())
  self.assertTrue(plan)
  self.assertTrue(all((x,z) in map(tuple,room['cells']) for x,y,z in plan))
 def test_open_wall(self):
  self.v[2:4,32,27]=0
  self.assertFalse(self.scan())
 def test_missing_roof(self):
  self.v[4,32,32]=0
  self.assertFalse(self.scan())
 def test_missing_floor(self):
  self.v[1,32,32]=0
  self.assertFalse(self.scan())
 def test_protected(self):
  self.d['lock'][30,31]=True
  self.assertFalse(self.scan())
 def test_previous_seating(self):
  self.v[2,33,33]=4
  self.assertFalse(self.scan())
 def test_second_door(self):
  self.v[2:4,27,34]=2
  self.assertFalse(self.scan())
 def test_closed_exit(self):
  self.v[2:4,26,32]=1
  self.assertFalse(self.scan())
if __name__=='__main__':main()
