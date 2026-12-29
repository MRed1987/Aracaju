"""Original, reference-based native Minecraft architecture. Local u=east, v=north, h=up."""
import math,collections
from dataclasses import dataclass
AIR='air'
WHITE='white_concrete'; IVORY='smooth_quartz'; CREAM='smooth_sandstone'; STONE='polished_diorite'; CHARCOAL='gray_concrete'; SAND='cut_sandstone'; WOOD='dark_oak_planks';GLASS='light_gray_stained_glass'; ROOF='red_terracotta'
@dataclass
class Building:
 x0:int;x1:int;z0:int;z1:int;ground:int
 def __post_init__(self):
  self.w=self.x1-self.x0;self.d=self.z1-self.z0;self.blocks={};self.details=[];self.ports=[];self.tests=[]
 def world(self,u,h,v):return (self.x0+u,self.ground+h,self.z1-1-v)
 def set(self,u,h,v,b,props=None):
  assert 0<=u<self.w and 0<=v<self.d and -2<=h<=45,(u,h,v,b,self.w,self.d)
  self.blocks[self.world(u,h,v)]=(b,props or {})
 def line(self,a,b,material,props=None):
  u,h,v=a;U,H,V=b
  for x in range(min(u,U),max(u,U)+1):
   for y in range(min(h,H),max(h,H)+1):
    for z in range(min(v,V),max(v,V)+1):self.set(x,y,z,material,props)
 def floor(self,h,material,u0=0,u1=None,v0=0,v1=None):
  self.line((u0,h,v0),(self.w-1 if u1 is None else u1,h,self.d-1 if v1 is None else v1),material)
 def shell(self,low,high,material,front=1):
  self.line((0,low,front),(self.w-1,high,front),material);self.line((0,low,self.d-1),(self.w-1,high,self.d-1),material)
  for u in (0,self.w-1):self.line((u,low,front),(u,high,self.d-1),material)
 def front(self,u,h,v,b,p=None):self.set(u,h,v,b,p)
 def frontal_arch(self,center,base,width,height,v=1,fill=GLASS,trim=CREAM,pointed=False,depth=0):
  # Whole-metre arch raster: real void or glass; a decorative surround is in actual neighboring wall cells.
  c=center;r=width/2;rise=(width/2 if not pointed else width*.7);spring=base+height-rise
  opening=set()
  for u in range(max(0,math.floor(c-r)-1),min(self.w,math.ceil(c+r)+1)):
   for y in range(base,base+height):
    t=abs(u+.5-c)/r
    if t>=1:continue
    limit=base+height-(rise*(t**1.25) if pointed else rise*(1-math.sqrt(max(0,1-t*t))))
    if y+.5<limit:opening.add((u,y));self.set(u,y,v,fill)
  for u,y in opening:
   for du,dh in [(1,0),(-1,0),(0,1)]:
    q=(u+du,y+dh)
    if q in opening or not 0<=q[0]<self.w:continue
    # Surround is proud of the facade when there is a reserved facade plane.
    self.set(q[0],q[1],v,trim)
    if depth and v>0:self.set(q[0],q[1],v-1,trim)
  return opening
 def side_window(self,u,center,base,width,height,material=GLASS,trim=IVORY,pointed=False):
  opens=set();r=width/2;rise=width*.65 if pointed else width*.5
  for v in range(max(2,math.floor(center-r)),min(self.d-1,math.ceil(center+r))):
   for h in range(base,base+height):
    t=abs(v+.5-center)/r
    if t>=1:continue
    cap=base+height-rise*(t if pointed else 1-math.sqrt(max(0,1-t*t)))
    if h+.5<cap:opens.add((v,h));self.set(u,h,v,material)
  for v,h in opens:
   for dv,dh in ((-1,0),(1,0),(0,1)):
    if (v+dv,h+dh) not in opens and 1<=v+dv<self.d:self.set(u,h+dh,v+dv,trim)
  for v in range(max(2,math.floor(center-r)),min(self.d-1,math.ceil(center+r))):self.set(u,base-1,v,trim)
  return opens
 def support(self,u,h,v,b=IVORY):self.set(u,h,v,b)
 def stair(self,u0,u1,start_v,base,count,material='quartz_stairs'):
  # Each consecutive block is one metre higher; native stair half rises connect the landings.
  for j in range(count):
   v=start_v+j;y=base+j
   for u in range(u0,u1+1):
    self.set(u,y,v,material,{'facing':'north','half':'bottom','shape':'straight','waterlogged':'false'})
    if y>base:self.line((u,base,v),(u,y-1,v),IVORY)
 def light(self,u,h,v):
  self.set(u,h,v,'sea_lantern')
 def sample(self,u,h,v,label):
  self.tests.append({'pos':self.world(u,h,v),'label':label})
 def detail(self,kind,parts,anchor,side='S'):
  # A local, original geometric detail located relative to a native supporting facade/floor.
  self.details.append({'kind':kind,'parts':parts,'anchor':anchor,'side':side})
def palace(x0,x1,z0,z1,g):
 b=Building(x0,x1,z0,z1,g);W,D=b.w,b.d;assert 35<=W<=41 and 24<=D<=30,(W,D)
 C=W/2;mid=W//2
 # Real stone foundation and two open, playable floors. Central hall spans front to rear.
 b.floor(-1,'stone_bricks');b.floor(0,'polished_diorite');b.shell(1,13,WHITE,1)
 b.floor(7,IVORY,1,W-2,2,D-2);b.floor(14,'smooth_stone',0,W-1,1,D-1)
 # Central entrance bay: large arch with three metres of unobstructed passage.
 opening=b.frontal_arch(C,1,6.0,6,1,AIR,CREAM,False,1)
 for u in range(mid-2,mid+2):
  b.set(u,1,0,AIR);b.set(u,2,0,AIR);b.set(u,3,0,AIR)
 b.ports.append({'label':'main palace entrance','outside':b.world(mid-1,1,0),'inside':b.world(mid-1,1,3)})
 # The photograph shows three narrow window bays per wing and a central triple arched window.
 bays=[3.5,8,12.5,W-12.5,W-8,W-3.5]
 for c in bays:
  b.frontal_arch(c,2,2.1,4,1,GLASS,IVORY,False,0)
  b.frontal_arch(c,8,2.3,5,1,GLASS,CREAM,False,1)
  for u in range(max(1,math.floor(c-1)),min(W-1,math.ceil(c+1))):
   b.set(u,1,1,STONE);b.set(u,7,1,STONE);b.set(u,6,1,IVORY)
 # Upper triple glazing; a narrow central doorway gives real access to the balcony.
 b.frontal_arch(C,8,4.0,5,1,GLASS,CREAM,False,1)
 for c in (C-3.0,C+3.0):b.frontal_arch(c,8,1.8,4,1,GLASS,CREAM,False,0)
 for u in (mid-1,mid):
  for h in (8,9):b.set(u,h,1,AIR)
 b.ports.append({'label':'upper balcony doorway','outside':b.world(mid-1,8,1),'inside':b.world(mid-1,8,2)})
 # Continuous plinth, external cornice and emphatic pilasters around the entrance and end bays.
 for u in range(W):
  b.set(u,0,0,STONE);b.set(u,13,0,STONE);b.set(u,14,0,IVORY)
 for u in (0,5,14,W-15,W-6,W-1):
  for h in range(1,13):b.set(u,h,0,'quartz_pillar',{'axis':'y'})
  b.set(u,1,0,STONE);b.set(u,12,0,CREAM)
 # Actual balcony floor: safely bounded within the mapped outline (not a decorative floating model).
 for lo,hi in [(mid-4,mid+3),(2,4),(W-5,W-3)]:
  for u in range(lo,hi+1):
   b.set(u,7,0,IVORY);b.set(u,8,0,'birch_fence',{'east':str(u<hi).lower(),'west':str(u>lo).lower(),'north':'false','south':'false','waterlogged':'false'})
  # Two central walk-through bays behind rail, rail itself acts as a safety barrier.
 # Back and side fenestration follows the two-storey rhythm, inspired rather than measured.
 for u in (0,W-1):
  for v in range(4,D-3,5):
   b.side_window(u,v,2,2.1,4,GLASS,IVORY);b.side_window(u,v,8,2.1,5,GLASS,CREAM)
  for v in range(1,D):
   b.set(u,0,v,STONE);b.set(u,7,v,IVORY);b.set(u,13,v,STONE)
 for u in range(3,W-2,5):
  for h in (2,3,4,8,9,10,11):b.set(u,h,D-1,GLASS)
 # Stepped ornate parapet, central crest and corner accent volumes.
 for u in range(W):
  for v in (1,D-1):b.set(u,15,v,IVORY)
 for v in range(1,D):
  for u in (0,W-1):b.set(u,15,v,IVORY)
 for u in range(W):
  h=16+int(max(0,2.3-abs(u+.5-C)*.40)) if abs(u+.5-C)<=7 else 16 if u<6 or u>=W-6 else 15
  for a in range(16,h+1):b.set(u,a,1,CREAM if a==h else IVORY)
 # Low hip roof behind the parapet. Not inferred exact structural plans.
 for inset in range(1,4):
  b.line((inset,14+inset,1+inset),(W-1-inset,14+inset,D-1-inset),ROOF)
 # Internal two spacious gallery wings + central atrium. Keep generous aisles.
 # Stairwell opens the actual upper floor and stairs connect it from main hall.
 for v in range(9,17):
  for u in range(mid-2,mid+2):b.set(u,7,v,AIR)
 b.stair(mid-1,mid+1,10,1,7)
 for u in range(mid-2,mid+2):
  b.set(u,7,17,IVORY)
  for h in (8,9):b.set(u,h,17,AIR)
 # Floor borders and red runner in main arrival hall; no obstruction of stairs.
 for v in range(2,10):
  for u in range(mid-2,mid+2):b.set(u,1,v,'red_carpet')
 # Interior gallery furnishings: actual benches, cases and display pedestals.
 for h in (0,7):
  for u0 in (4,W-8):
   for v in (5,10,15,20):
    if v>=D-2:continue
    b.line((u0,h+1,v),(u0+2,h+1,v),'dark_oak_planks')
    b.line((u0,h+2,v),(u0+2,h+2,v),'glass')
    b.set(u0+1,h+3,v,'smooth_quartz_slab',{'type':'bottom','waterlogged':'false'})
  for u in (8,W-9):
   for v in (4,D-5):
    b.set(u,h+1,v,'dark_oak_stairs',{'facing':'north','half':'bottom','shape':'straight','waterlogged':'false'})
  for u in (7,W-8,mid):
   for v in (4,12,D-5):
    if h==0 and u==mid and v in range(9,18):continue
    b.light(u,h+6,v)
 # Physical interior columns.
 for u in (mid-5,mid+4):
  for v in (5, D-6):
   for h in range(1,7):b.set(u,h,v,'quartz_pillar',{'axis':'y'})
 # Upper gallery clearance test, entry and stair tests.
 b.sample(mid-1,1,1,'real entry portal');b.sample(mid-1,2,1,'entry headroom');b.sample(3,10,1,'upper arched glazing')
 b.sample(mid,4,13,'native staircase');b.sample(mid,7,17,'upper landing');b.sample(mid,15,1,'physical roof parapet');b.sample(4,1,5,'physical exhibit case base')
 return b
def church(x0,x1,z0,z1,g):
 b=Building(x0,x1,z0,z1,g);W,D=b.w,b.d;assert 11<=W<=14 and 20<=D<=29,(W,D)
 C=W/2;mid=W//2
 # Actual nave shell and usable interior. Ground floor is a continuous walkable space.
 b.floor(-1,'stone_bricks');b.floor(0,'smooth_stone');b.shell(1,10,CREAM,1)
 # Three pointed open arch portals. Main entrance remains a three-block-high passage.
 centers=(2.0,C,W-2.0)
 for j,u in enumerate(centers):
  b.frontal_arch(u,1,2.6 if j!=1 else 3.2,5 if j==1 else 4,1,AIR,IVORY,True,0)
  uu=math.floor(u)
  b.set(uu,1,0,AIR);b.set(uu,2,0,AIR)
  b.ports.append({'label':'church portal '+str(j+1),'outside':b.world(uu,1,0),'inside':b.world(uu,1,3)})
 # Central tall lancet and two high circular openings expressed in actual colored glass.
 b.frontal_arch(C,6,2.7,5,1,GLASS,IVORY,True,0)
 for c in (2.0,W-2.0):
  for u in range(max(1,int(c-1)),min(W-1,int(c+1))):
   for h in (7,8):b.set(u,h,1,'light_blue_stained_glass')
 # Tall cream pilasters, plinth and projecting moldings.
 for u in (0,4,W-5,W-1):
  for h in range(1,10):b.set(u,h,0,'quartz_pillar',{'axis':'y'})
  b.set(u,1,0,STONE);b.set(u,9,0,IVORY)
 for u in range(W):
  b.set(u,0,0,STONE);b.set(u,10,0,IVORY)
 # Side elevations: five pointed tall window bays with actual stained-glass and sill.
 for u in (0,W-1):
  for v in range(4,D-2,4):b.side_window(u,v,3,2.0,6,'light_blue_stained_glass',IVORY,True)
  for v in range(1,D):
   b.set(u,0,v,STONE);b.set(u,10,v,IVORY)
 for u in range(mid-2,mid+2):
  for h in range(3,9):b.set(u,h,D-1,'light_blue_stained_glass')
 # The nave has a physical pitched red tile roof, left/right slope rising toward center.
 for u in range(W):
  h=11+min(u,W-1-u)//2
  for v in range(2,D):
   b.set(u,h,v,'brick_stairs',{'facing':'east' if u<W/2 else 'west','half':'bottom','shape':'straight','waterlogged':'false'})
  for hh in range(11,h+1):b.set(u,hh,D-1,CREAM)
 # Elaborate asymmetric front shape: a central triangular gable and an actual right bell tower.
 for u in range(W):
  h=11+int(max(0,4.3-abs(u+.5-C)*1.0))
  for hh in range(11,h+1):b.set(u,hh,1,IVORY if hh==h else CREAM)
 # Left small gable, central pointed top and right tower rising higher than nave.
 for u in range(0,4):
  h=11+int(max(0,2.0-abs(u-1.5)))
  for hh in range(11,h+1):b.set(u,hh,0,CREAM if hh<h else IVORY)
 # Real belfry walls and internal air (non-walkable until a documented stair can be built).
 lo=W-4;hi=W-1;v0=1;v1=4
 for h in range(10,19):
  for u in range(lo,hi+1):
   for v in range(v0,v1+1):
    if u in (lo,hi) or v in (v0,v1):b.set(u,h,v,IVORY if h in (10,15,18) else CREAM)
 for h in (16,17):
  for u in (lo+1,lo+2):b.set(u,h,v0,AIR);b.set(u,h,v1,AIR)
  for v in (v0+1,v0+2):b.set(lo,h,v,AIR);b.set(hi,h,v,AIR)
 for u in range(lo,hi+1):
  for v in range(v0,v1+1):b.set(u,18,v,IVORY)
 for u in range(lo+1,hi):
  for v in range(v0+1,v1):b.set(u,19,v,IVORY);b.set(u,20,v,IVORY)
 b.set(lo+1,21,v0+1,'quartz_pillar',{'axis':'y'});b.set(lo+1,22,v0+1,'lightning_rod',{'facing':'up','powered':'false','waterlogged':'false'})
 # The front gable has a native decorative cross, not a fictional statue.
 b.set(mid-1,16,1,IVORY);b.set(mid-1,17,1,IVORY);b.set(mid-2,16,1,IVORY);b.set(mid,16,1,IVORY)
 # Real altar and rows of usable native pew blocks. Center aisle and side passage clear.
 for v in range(5,D-5,3):
  for a,c in ((2,mid-2),(mid+1,W-3)):
   for u in range(a,c+1):b.set(u,1,v,'dark_oak_stairs',{'facing':'north','half':'bottom','shape':'straight','waterlogged':'false'})
 for u in range(mid-2,mid+2):
  for v in range(D-4,D-2):b.set(u,1,v,IVORY)
 b.line((mid-1,2,D-3),(mid,2,D-3),CREAM)
 b.set(mid-1,3,D-2,'gold_block');b.set(mid-1,4,D-2,'gold_block');b.set(mid-2,4,D-2,'gold_block');b.set(mid,4,D-2,'gold_block');b.set(mid-1,5,D-2,'gold_block')
 # Tall nave columns are physical and do not obstruct the aisles.
 for u in (1,W-2):
  for v in range(4,D-2,5):
   for h in range(1,9):b.set(u,h,v,'quartz_pillar',{'axis':'y'})
 for v in range(5,D-2,5):
  b.light(mid,10,v)
  for h in range(11,13):b.set(mid,h,v,'chain',{'axis':'y','waterlogged':'false'})
 for v in range(3,D-4):
  for u in (mid-1,mid):b.set(u,1,v,'red_carpet')
 b.sample(mid,1,1,'central real church portal');b.sample(mid,2,1,'central entry headroom')
 b.sample(mid,2,6,'clear nave aisle');b.sample(2,1,5,'physical pew')
 b.sample(lo+1,16,v0,'open belfry arch');b.sample(lo,18,v0,'actual bell tower cornice');b.sample(mid-1,4,D-2,'physical sanctuary cross')
 return b
