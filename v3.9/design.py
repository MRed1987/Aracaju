"""Original native Minecraft architecture aligned to the observed 1 m polygon raster."""
import math,collections
AIR={'air','cave_air','void_air','light'}
IVORY='smooth_quartz';MUSEUM='smooth_sandstone';CULTURE='light_gray_concrete';STONE='polished_diorite';TRIM='calcite';BLUE='blue_stained_glass';GLASS='light_gray_stained_glass';WOOD='dark_oak_planks';ROOF='red_terracotta';GRAY='polished_andesite'
def contains(poly,x,z):
 inside=False
 for (a,b),(c,d) in zip(poly,poly[1:]):
  if (b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a:inside=not inside
 return inside
def steps(facing):
 return {'facing':facing,'half':'bottom','shape':'straight','waterlogged':'false'}
def fence():
 return {'north':'false','south':'false','east':'false','west':'false','waterlogged':'false'}
class Building:
 def __init__(self,k,outline,g):
  self.k=k;self.ground=g;self.east=k=='museu';self.front_dir=1 if self.east else -1
  loX=math.floor(min(p[0] for p in outline));hiX=math.ceil(max(p[0] for p in outline));loZ=math.floor(min(p[1] for p in outline));hiZ=math.ceil(max(p[1] for p in outline))
  self.x0,self.x1,self.z0,self.z1=loX,hiX,loZ,hiZ;self.w=hiZ-loZ;self.d=hiX-loX
  self.mask={(u,v) for u in range(self.w) for v in range(self.d) if contains(outline,*self.center(u,v))}
  self.rows={u:sorted(v for U,v in self.mask if U==u) for u in range(self.w)};self.rows={u:vs for u,vs in self.rows.items() if vs};self.fronts={u:min(vs) for u,vs in self.rows.items()}
  self.first=min(self.rows);self.last=max(self.rows);self.mid=(self.first+self.last+1)//2
  self.blocks={};self.ports=[];self.tests=[];self.stairs=[];self.rooms={};self.atr=None
  self.cols={self.world(u,0,v)[::2] for u,v in self.mask}
 def center(self,u,v):
  X,Y,Z=self.world(u,0,v);return X+.5,Z+.5
 def world(self,u,h,v):
  return (self.x1-1-v if self.east else self.x0+v,self.ground+h,self.z0+u if self.east else self.z1-1-u)
 def local(self,x,z):
  return (z-self.z0 if self.east else self.z1-1-z,self.x1-1-x if self.east else x-self.x0)
 def set(self,u,h,v,n,props=None):
  if (u,v) not in self.mask:return False
  assert -2<=h<=30
  self.blocks[self.world(u,h,v)]=(n,props or {});return True
 def get(self,u,h,v):
  return self.blocks.get(self.world(u,h,v),('air',{}))[0]
 def line(self,u0,u1,h0,h1,v0,v1,n,props=None):
  for u in range(u0,u1+1):
   for h in range(h0,h1+1):
    for v in range(v0,v1+1):self.set(u,h,v,n,props)
 def sample(self,u,h,v,label):
  assert (u,v) in self.mask
  self.tests.append({'pos':self.world(u,h,v),'label':label})
 def front(self,u,h,depth,n,props=None):
  if u in self.fronts:return self.set(u,h,self.fronts[u]+depth,n,props)
 def isboundary(self,u,v):
  return any((u+du,v+dv) not in self.mask for du,dv in ((1,0),(-1,0),(0,1),(0,-1)))
 def arch(self,c,w,base,height,material,trim=IVORY):
  # Raster physically open arched portal or glazed opening, with separate surrounding masonry.
  opens=set();r=w/2
  for u in range(math.floor(c-r)-1,math.ceil(c+r)+1):
   if u not in self.fronts:continue
   t=abs(u+.5-c)/r
   if t>=1:continue
   top=base+height-r*(1-math.sqrt(max(0.,1-t*t)))
   for h in range(base,base+height):
    if h+.5<top:
     self.front(u,h,1,material);opens.add((u,h))
  for u,h in sorted(opens):
   for du,dh in ((-1,0),(1,0),(0,1)):
    if (u+du,h+dh) not in opens:self.front(u+du,h+dh,1,trim)
  for u in range(math.floor(c-r),math.ceil(c+r)):
   if u in self.fronts and material!='air':self.front(u,base-1,0,STONE)
  return opens
 def portal(self,c,w,high,step):
  self.arch(c,w,1,high,'air')
  for u in range(math.floor(c-w/2),math.ceil(c+w/2)):
   if abs(u+.5-c)>=w/2 or u not in self.fronts:continue
   f=self.fronts[u]
   if step:self.set(u,0,f,'smooth_quartz_stairs',steps('west' if self.east else 'east'))
   else:self.set(u,0,f,STONE)
   for h in (1,2,3):self.set(u,h,f,'air')
   for v in range(f+1,f+4):
    self.set(u,1,v,'air');self.set(u,2,v,'air')
  u=math.floor(c);f=self.fronts[u]
  self.ports.append({'label':'main entrance' if self.k=='museu' else 'arched entrance '+str(len(self.ports)+1),'outside':self.world(u,1,f),'inside':self.world(u,1,f+3),'u':u,'v0':f,'v1':f+3})
  self.sample(u,1,f+1,'real entry portal');self.sample(u,2,f+1,'entry headroom')
 def stair(self,u0,v0):
  for j in range(7):
   v=v0+j;h=j+1
   for u in (u0,u0+1):
    assert (u,v) in self.mask
    for hh in range(1,h):self.set(u,hh,v,IVORY)
    self.set(u,h,v,'quartz_stairs',steps('west' if self.east else 'east'))
    # Keep two entire blocks of headroom, including the upper floor cutout.
    self.set(u,h+1,v,'air');self.set(u,h+2,v,'air')
    self.stairs.append(self.world(u,h,v))
   if j>=4:
    for u in (u0,u0+1):self.set(u,7,v,'air' if h<7 else 'quartz_stairs',{} if h<7 else steps('west' if self.east else 'east'))
  for u in (u0,u0+1):
   self.set(u,7,v0+7,IVORY);self.set(u,8,v0+7,'air');self.set(u,9,v0+7,'air')
  self.sample(u0,4,v0+3,'actual staircase');self.sample(u0,7,v0+7,'upper landing')
 def bench(self,u,v,h=0):
  for a in range(u,u+3):self.set(a,h+1,v,'dark_oak_stairs',steps('west' if self.east else 'east'))
 def furniture_case(self,u,v,h=0,accent='orange_terracotta'):
  for a in (u,u+1):
   self.set(a,h+1,v,WOOD);self.set(a,h+2,v,'glass');self.set(a,h+3,v,'smooth_quartz_slab',{'type':'bottom','waterlogged':'false'})
  self.set(u,h+2,v,accent)
 def verify(self):
  assert all(p[::2] in self.cols for p in self.blocks)
  for port in self.ports:
   for v in range(port['v0'],port['v1']+1):
    u=port['u'];assert self.get(u,1,v) in AIR and self.get(u,2,v) in AIR and self.get(u,0,v) not in AIR,(self.k,port,v)
  for X,Y,Z in self.stairs:
   assert self.blocks.get((X,Y,Z),('air',))[0]=='quartz_stairs' and all(self.blocks.get((X,Y+i,Z),('air',))[0] in AIR for i in (1,2)),(self.k,X,Y,Z)
  return self
def architecture(k,outline,g):
 b=Building(k,outline,g);W=b.w;m=b.mid;museum=b.east;wall=MUSEUM if museum else CULTURE;glass=BLUE if museum else GLASS
 assert 32<=W<=42 and len(b.mask)>900
 # Native foundation, exterior boundary walls, real floors and two-storey volume.
 # West annex of the mapped museum is a lower connected volume.
 def ht(v):return 14 if not museum or v<31 else 10
 for u,v in sorted(b.mask):
  b.set(u,-1,v,'stone_bricks')
  b.set(u,0,v,STONE if (u+v)%6 else GRAY)
  b.set(u,7,v,IVORY)
  H=ht(v)
  b.set(u,H,v,'smooth_stone')
  if b.isboundary(u,v):
   for h in range(1,H):b.set(u,h,v,wall)
   for h in (1,6,7,H-1):b.set(u,h,v,STONE if h==1 else IVORY)
   b.set(u,H,v,IVORY);b.set(u,H+1,v,IVORY)
 # Upper storey side/rear windows: wherever the side wall truly borders open space.
 for u,v in sorted(b.mask):
  if v<=b.fronts[u]+2 or not b.isboundary(u,v):continue
  H=ht(v)
  if (u%5 in (2,3) and (u,v+1) not in b.mask) or (v%5 in (2,3) and ((u-1,v) not in b.mask or (u+1,v) not in b.mask)):
   for h in (2,3,4,8,9,10):
    if h<H-1:b.set(u,h,v,glass)
   b.set(u,5,v,IVORY)
 # Front masonry one metre behind mapped edge, with real projecting pilasters and sills.
 for u in range(b.first+1,b.last):
  f=b.fronts[u]
  if (u,f+1) not in b.mask:continue
  for h in range(1,14):
   b.set(u,h,f,'air');b.set(u,h,f+1,wall)
  for h in (6,7,13):
   b.set(u,h,f+1,IVORY);b.set(u,h,f,STONE if h==7 else IVORY)
  b.set(u,14,f,IVORY);b.set(u,15,f,IVORY)
  b.set(u,0,f,STONE)
 # Main front window bays and large arch entrances.
 wing=[m-d for d in (14,10,6)] + [m+d for d in (6,10,14)]
 if museum:wing=[m-d for d in (14,10,7)]+[m+d for d in (7,10,14)]
 for c in wing:
  if b.first+2<c<b.last-1:
   b.arch(c+.5,2.4,2,4,glass);b.arch(c+.5,2.4,8,5,glass)
 if museum:
  b.portal(m+.5,5,5,True)
  for c in (m-3,m,m+3):b.arch(c+.5,2.4,8,5,glass)
 else:
  for c in (m-4,m,m+4):b.portal(c+.5,3.2,5,False)
  for c in (m-4,m,m+4):b.arch(c+.5,2.4,8,5,glass)
 # Native bay divisions and architectural hierarchy.
 pil=[b.first+1,b.last-1,m-16,m-12,m-8,m+8,m+12,m+16]
 if not museum:pil.extend([m-6,m+6])
 for u in sorted(set(pil)):
  if b.first<u<b.last and u in b.fronts:
   for h in range(2,13):b.front(u,h,0,'quartz_pillar',{'axis':'y'})
   b.front(u,1,0,STONE);b.front(u,12,0,IVORY);b.front(u,13,0,TRIM)
 for u in range(m-6,m+7):
  if u not in b.fronts:continue
  b.front(u,7,0,IVORY)
  f=b.fronts[u];props=fence();north=u-1 if b.east else u+1;south=u+1 if b.east else u-1;props['north']=str(m-6<=north<=m+6 and b.fronts.get(north)==f).lower();props['south']=str(m-6<=south<=m+6 and b.fronts.get(south)==f).lower();b.front(u,8,0,'birch_fence',props)
  b.front(u,15,0,IVORY)
  h=16+int(max(0,3-abs(u-m)*.44)) if museum else 16+int(max(0,2-abs(u-m)*.35))
  for y in range(16,h+1):b.front(u,y,1,IVORY if y==h else wall)
 # Real upper balcony entrance on culture central bay, railing remains in front.
 if not museum:
  for u in (m-1,m):
   for h in (8,9,10):b.front(u,h,1,'air')
   # Inner balcony walkway, guard in front of it.
   b.front(u,7,1,IVORY)
  b.sample(m,8,b.fronts[m]+1,'open balcony doorway')
 # Actual upper roof, tiled hipped silhouette inside parapet, with glazed skylight over the museum atrium.
 for u,v in sorted(b.mask):
  H=ht(v)
  if b.isboundary(u,v):continue
  if all((u+du,v+dv) in b.mask for du,dv in ((2,0),(-2,0),(0,2),(0,-2))):
   if museum and m-5<=u<=m+5 and 10<=v<=21:
    b.set(u,H,v,'glass');b.set(u,H+1,v,'glass')
   else:b.set(u,H+1,v,ROOF)
  if all((u+du,v+dv) in b.mask for du,dv in ((4,0),(-4,0),(0,4),(0,-4))) and not (museum and m-6<=u<=m+6 and 9<=v<=22):
   b.set(u,H+2,v,ROOF)
 if museum:
  # Documented double-height atrium and usable upper gallery, with glass skylight.
  atr=(m-5,m+5,10,21);b.atr=atr
  for u in range(atr[0],atr[1]+1):
   for v in range(atr[2],atr[3]+1):
    for h in (7,8):b.set(u,h,v,'air')
  for v in range(9,23):
   for u in (m-6,m+6):
    b.set(u,8,v,'birch_fence',{'east':'true','west':'true','north':'false','south':'false','waterlogged':'false'})
  for u in range(m-5,m+6):
   for v in (9,22):b.set(u,8,v,'birch_fence',{'north':'true','south':'true','east':'false','west':'false','waterlogged':'false'})
  # Open atrium central sculptural display (original, no copied artwork).
  for v in range(14,18):
   for u in range(m-1,m+2):b.set(u,1,v,GRAY)
  for u in range(m-1,m+2):
   for v in range(14,18):b.set(u,2,v,'dark_oak_slab',{'type':'bottom','waterlogged':'false'})
  b.set(m,3,15,'gold_block');b.set(m,4,15,'glass')
  b.rooms={'atrium':'double-height hall and native balcony rail','galleries':'original cases and interactive-style decorative terminals','annex':'connected rear gallery and service wing','circulation':'two native stair flights'}
  for h in (0,7):
   for u in (b.first+4,b.last-6):
    for v in (5,10,16,22):
     b.furniture_case(u,v,h,'orange_terracotta' if (v+h)%2 else 'cyan_terracotta')
     if (u,v+2) in b.mask:b.set(u,h+1,v+2,'polished_blackstone');b.set(u,h+2,v+2,'cyan_stained_glass')
   for v in (5,25):b.bench(m-1,v,h)
  # Rear wing connected publicly through the mapped passage where possible.
  for u in range(m-5,m+6):
   for v in (26,27):
    if (u,v) in b.mask:b.set(u,1,v,'air');b.set(u,2,v,'air')
  b.sample(m,7,15,'atrium upper void');b.sample(m,14,15,'actual glass skylight')
  b.sample(m-6,8,14,'upper atrium railing')
 else:
  # Library and multipurpose cultural room, not exact historic interior plans.
  for h in (0,7):
   for u in range(b.first+4,m-3,3):
    for v in (8,12,16,20,24):
     if all((u+i,v) in b.mask for i in range(2)):
      b.line(u,u+1,h+1,h+2,v,v,'bookshelf')
      b.set(u,h+3,v,'dark_oak_slab',{'type':'bottom','waterlogged':'false'})
   for v in (8,12,16,20,24):
    b.bench(m+5,v,h)
   for u in (m-1,m,m+1):
    for v in range(6,23):
     if (u,v) in b.mask and b.get(u,h+1,v)=='air':b.set(u,h+1,v,'red_carpet')
  for u in range(m+3,m+11):
   for v in range(23,26):
    b.set(u,1,v,WOOD);b.set(u,2,v,'dark_oak_slab',{'type':'bottom','waterlogged':'false'})
  b.rooms={'library':'native bookshelf rows and reading benches','multipurpose_room':'original seating and raised stage','upper_gallery':'furnished gallery plus opening onto front balcony','circulation':'two real stairs'}
  b.sample(b.first+4,1,8,'native bookshelf');b.sample(m+6,1,23,'physical stage')
 # Stair corridors and actual lights, after furnishing to guarantee headroom.
 for u in (m-9,m+8):b.stair(u,12 if museum else 10)
 for h in (6,13):
  for v in (5,11,19,25):
   for u in (m-11,m+11):
    if (u,v) in b.mask and h<ht(v):b.set(u,h,v,'sea_lantern')
 if museum:
  for v in (11,20):
   for u in (m-4,m+4):
    b.set(u,13,v,'sea_lantern')
 # Native entrance and facade sample anchors.
 b.sample(m,2,b.fronts[m]+1,'central opening')
 b.sample(wing[0],9,b.fronts[wing[0]]+1,'glazed upper window')
 return b.verify()
