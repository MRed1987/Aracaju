"""Constrain terrain replacement to mapped polygons and independently audited old-shell overlaps."""
from design import architecture,AIR
from streets import frontage
import math,collections
def plan_site(k,info,world,entities):
 b=architecture(k,info['mapped_outline'],info['ground_y']);g=b.ground
 plan={};protected=set();extra=set()
 def top(x,z):
  for y in range(g+32,g,-1):
   n=world.get(x,y,z)
   if n not in AIR:return y-g,n
  return 0,world.get(x,g,z)
 if k=='museu':
  # The taller white western neighboring structure overlaps the OSM polygon by one voxel.
  # Preserve its complete original columns rather than cutting a hole in the neighbor.
  protected={(x,z) for x,z in b.cols if x<=6078 and top(x,z)[0]>=15}
  for x in range(6087,6125):
   for z in range(-10535,-10500):
    if (x,z) in b.cols:continue
    H,n=top(x,z)
    if H>=7 and n in ('smooth_quartz','smooth_stone','stone_brick_slab','red_terracotta','cut_sandstone_slab','terracotta'):
     extra.add((x,z))
 else:
  for x in range(6015,6053):
   for z in range(-11467,-11425):
    if (x,z) in b.cols:continue
    H,n=top(x,z)
    # Exact identified former pink generic shell and overhangs, not trees, road or neighboring buildings.
    if H>=7 and n in ('polished_diorite_slab','quartz_slab','white_concrete') and min(abs(x-X)+abs(z-Z) for X,Z in b.cols)<=3:extra.add((x,z))
 allowed=b.cols-protected
 for x,z in allowed|extra:
  for y in range(g+1,g+35):
   q=world.get(x,y,z)
   if q not in AIR:plan[(x,y,z)]=('air',{})
 for p,s in b.blocks.items():
  if p[::2] in allowed:plan[p]=s
 assert len(extra)>20,(k,len(extra))
 assert all(p[::2] in allowed|extra for p in plan)
 street=frontage(k,b,world,plan,entities)
 return b,plan,protected,extra,street
def connectivity(b,new):
 """BFS on true native floor cells with two metres of clear headroom; stairs separately verified."""
 def reachable(start,h):
  def walk(u,v):
   if (u,v) not in b.mask:return False
   X,Y,Z=b.world(u,h,v)
   return new.get(X,Y,Z) in AIR|{'red_carpet'} and new.get(X,Y+1,Z) in AIR and new.get(X,Y-1,Z) not in AIR
  assert walk(*start),(b.k,'start',start,h)
  path={start};q=collections.deque([start])
  while q:
   u,v=q.popleft()
   for p in ((u-1,v),(u+1,v),(u,v-1),(u,v+1)):
    if p not in path and walk(*p):path.add(p);q.append(p)
  return path
 p=b.ports[len(b.ports)//2];start=(p['u'],p['v1']);ground=reachable(start,1)
 v0=12 if b.east else 10
 stair_goals=[(b.mid-9,v0-1),(b.mid+8,v0-1)]
 assert all(s in ground for s in stair_goals),(b.k,'ground staircase approach',stair_goals,len(ground))
 upper=reachable((b.mid-9,v0+7),8)
 assert (b.mid+8,v0+7) in upper,(b.k,'upper landing connection',len(upper))
 for x,y,z in b.stairs:
  assert new.get(x,y,z)=='quartz_stairs' and all(new.get(x,y+i,z) in AIR for i in (1,2)),(b.k,'step',x,y,z)
 if b.east:
  # Lower hall reaches through the proper mapped rear connector, rather than a disjoint annex.
  assert any(v>=35 for u,v in ground),(b.k,'rear wing disconnected')
  assert new.get(*b.world(b.mid,7,15)) in AIR
 else:
  assert (b.mid,b.fronts[b.mid]+1) in upper,(b.k,'balcony doorway')
 return {'ground_reachable_cells':len(ground),'upper_reachable_cells':len(upper),'verified_steps_with_headroom':len(b.stairs),'connected_staircases':2,'rear_wing_or_balcony_connected':True}
