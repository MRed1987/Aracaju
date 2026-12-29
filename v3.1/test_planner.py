from planner import *
# A synthetic 1:1 flat square street graph validates closed direction and swept clearance.
one={'origin_lat':0.,'origin_lon':0.,'scale':1.}
def latlon(x,z):
 return [math.degrees(x/6371000),math.degrees(2*math.atan(math.exp(-z/6371000))-math.pi/2)]
pts=[(0,0),(70,0),(70,55),(0,55)]
ways=[{'id':i,'nodes':[i,(i+1)%4],'coords':[latlon(*pts[i]),latlon(*pts[(i+1)%4])],'tags':{'highway':'residential','oneway':'yes'}} for i in range(4)]
source={'ways':ways}
r=loops(source,one);assert len(r)==1,r
assert r[0]['ways']==[0,1,2,3]
assert all(a==b for a,b in zip(r[0]['points'].shape,(4,2)))
class Flat:
 def surface(self,x,z):return (-1579,'gray_concrete',True)
 def old_objects(self,xy,y):return None
q=points_for(r[0]['points'],0,3.0)
v=validate(Flat(),q,'bus',None,None);assert v and v['length_m']>200 and v['footprint_cells']>0
class Blocked(Flat):
 def surface(self,x,z):
  return (-1579,'glass',False) if 29<=x<=35 and -8<=z<=8 else super().surface(x,z)
assert validate(Blocked(),q,'bus',None,None) is None
assert validate(Flat(),q,'car',cKDTree([[0,15]]),None) is None
ways[2]['tags']['oneway']='-1';assert not loops(source,one)
print('SYNTHETIC GRAPH, ONEWAY, SWEPT FOOTPRINT AND OBSTACLE TESTS PASSED')
