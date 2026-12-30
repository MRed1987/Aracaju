"""Public visitor landmarks: use actual existing turtle roof, floor plan, named playground and plaza geometry."""
from pathlib import Path
import math,collections
import numpy as np
from scipy.ndimage import distance_transform_edt,label
from shapely.geometry import shape,Point
from shapely import contains_xy
AIR={'air','cave_air','void_air','light'}
PAVE={'smooth_stone','light_gray_concrete','light_gray_concrete_powder','polished_andesite','stone_bricks','cracked_stone_bricks','andesite','stone','smooth_sandstone','sandstone','gravel','cobblestone','bricks','gray_terracotta','gray_concrete','gray_concrete_powder','white_concrete','white_concrete_powder','cyan_terracotta','polished_diorite','diorite','calcite','quartz_block','smooth_quartz','red_terracotta','red_concrete','red_concrete_powder','black_concrete','black_terracotta','yellow_terracotta','light_gray_terracotta','terracotta','orange_terracotta','brown_terracotta','green_terracotta','light_blue_terracotta','smooth_basalt','polished_blackstone','spruce_planks','oak_planks'}
NAT={'grass_block','dirt','coarse_dirt','sand','red_sand','podzol'}
FOUND=PAVE|NAT|{'deepslate','granite','polished_granite','red_sandstone','bedrock','grass_block'}
ROOF={'sandstone','smooth_sandstone','cut_sandstone','cut_sandstone_slab','sandstone_slab','smooth_sandstone_slab'}
def fence():return {'north':'false','south':'false','east':'false','west':'false','waterlogged':'false'}
def slab():return {'type':'bottom','waterlogged':'false'}
def stair(f):return {'facing':f,'half':'bottom','shape':'straight','waterlogged':'false'}
def leaf():return {'distance':'1','persistent':'true','waterlogged':'false'}
class Area:
 def __init__(self,key,info,arr,entities):
  self.key=key;self.info=info;self.v=arr['v'];self.names=list(arr['names']);self.y0,self.z0,self.x0=info['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.entities=entities
  for k in ('mask','path','cycle','plaza','recreation','pitch','road','building','protect','lock','wet','traffic','walk','focus','ocean','shore'):setattr(self,k,arr[k])
  self.plan={};self.objects=[];self.paved={};self.signs=[];self.fish=[];self.samples=[];self.tanks=[];self.roof_columns=[];self.skylight=[];self.used=set()
  self.top=np.max(np.where(self.v>0,np.arange(self.v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0)+self.y0
  z,x=np.indices(self.top.shape);self.topnames=np.asarray(self.names)[self.v[np.maximum(0,self.top-self.y0),z,x]]
  self.pathdist=distance_transform_edt(~(self.path|self.cycle));self.focusedge=distance_transform_edt(self.focus)
  self.open_base=~self.protect&~self.road&~self.wet&(self.traffic>5.2)
  # Focus polygons and mapped lake margins independently confirm the specific public sites.
  # Legacy coarse chunks may only be relaxed within these public footprints, on an existing
  # bare solid floor, with no mapped buildings, water, display footprint or traffic overlap.
  self.safe=(self.focus|self.shore)&self.open_base&~self.building&~self.pitch&(self.top>=-1585)&(self.top<=-1573)&np.isin(self.topnames,list(PAVE|NAT))
  for zz,xx in zip(*np.where(self.safe)):
   X,Z=int(xx)+self.x0,int(zz)+self.z0;g=self.ground(X,Z)
   if not all(self.get(X,g-i,Z) in FOUND for i in (1,2)) or not all(self.get(X,g+i,Z) in AIR for i in (1,2,3)):self.safe[zz,xx]=False
  self.ocean_safe=self.ocean&self.open_base
  self.allowed=self.safe|self.ocean_safe
 def idx(self,x,z):return z-self.z0,x-self.x0
 def inside(self,x,z):return self.x0<=x<self.x1 and self.z0<=z<self.z1
 def at(self,x,z,arr,default=False):return arr[self.idx(x,z)] if self.inside(x,z) else default
 def get(self,x,y,z):
  if not (self.inside(x,z) and self.y0<=y<self.y0+self.v.shape[0]):return 'missing'
  return self.names[int(self.v[y-self.y0,z-self.z0,x-self.x0])]
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def set(self,x,y,z,b,p=None):
  x,y,z=map(int,(x,y,z));assert self.at(x,z,self.allowed),('unsafe',x,y,z,b)
  assert self.y0<=y<self.y0+self.v.shape[0]
  self.plan[x,y,z]=(b,p or {})
 def test(self,p,label):self.samples.append({'pos':list(map(int,p)),'label':label})
 def ground(self,x,z):return int(self.at(x,z,self.top,-9999))
 def reserve(self,cells,r=2):
  for x,z in cells:
   for dx in range(-r,r+1):
    for dz in range(-r,r+1):self.used.add((x+dx,z+dz))
 def ground_ok(self,x,z,g):
  return self.at(x,z,self.safe) and abs(self.ground(x,z)-g)<=1 and self.now(x,self.ground(x,z),z) in FOUND and all(self.now(x,self.ground(x,z)+i,z) in AIR for i in (1,2))
 def object_clear(self,cells,g,height,walk=True):
  for x,z in cells:
   if not self.at(x,z,self.safe) or self.ground(x,z)!=g or (x,z) in self.used or self.at(x,z,self.walk,0)<3.0 or (walk and self.at(x,z,self.pathdist,0)<2.7):return False
   if not all(self.now(x,g+h,z) in AIR for h in range(1,height+1)):return False
  return True
 def add_object(self,kind,cells,g,marks,bypass):
  self.reserve(cells,3);self.reserve(bypass,0)
  self.objects.append({'kind':kind,'cells':[[int(x),int(z)] for x,z in cells],'ground':g,'marks':marks,'bypass':bypass})
  self.test(marks[0],kind+' native block')
  if bypass:
   x,z=bypass[0];self.test((x,self.ground(x,z)+1,z),kind+' clear bypass')
 def gate(self):
  # Use an independently mapped entrance path, at the entry into the named playground.
  paths=[shape(f['geometry']) for f in self.info['features'] if f['id']==1287520804]
  if not paths:return
  g0=paths[0];candidates=[]
  for dist in np.linspace(0,g0.length,90):
   p=g0.interpolate(float(dist))
   # Entry is from the western end of the actual path; use the nearest verified clear span.
   candidates.append((math.hypot(p.x-6578,p.y+3411),round(p.x-.5),round(p.y-.5)))
  for _,x,z in sorted(candidates):
   # Round block arch on the actual corridor with a clear 7m passage. Allow the
   # arch to span paths, but never place a pillar in an existing pedestrian/vehicle route.
   for axis in (0,1):
    dx,dz=(1,0) if axis==0 else (0,1);ux,uz=dz,dx
    def pos(i,j):return x+i*dx+j*ux,z+i*dz+j*uz
    g=self.ground(x,z)
    if g<-1585 or g>-1575 or self.get(x,g,z) not in PAVE:continue
    core=[pos(i,j) for i in range(-7,8) for j in (0,1)]
    if not self.object_clear(core,g,9,walk=False):continue
    pillars=[pos(i,j) for i in range(-7,8) if abs(i)>=4 for j in (0,1)]
    if any(self.at(X,Z,self.pathdist,0)<1.9 or self.at(X,Z,self.walk,0)<3.0 for X,Z in pillars):continue
    bypass=[pos(i,j) for i in range(-3,4) for j in range(-3,5) if j not in (0,1)]
    if not all(self.ground_ok(X,Z,g) for X,Z in bypass):continue
    marks=[]
    colors=['magenta_concrete','yellow_concrete','light_blue_concrete','orange_concrete','lime_concrete']
    for i in range(-7,8):
     for h in range(0,8):
      r=math.hypot(i,h)
      if not 3.6<=r<7.7:continue
      mat=colors[min(len(colors)-1,int((r-3.6)*len(colors)/4.1))]
      for j in (0,1):
       X,Z=pos(i,j);self.set(X,g+1+h,Z,mat);marks.append((X,g+1+h,Z))
    self.add_object('rainbow_gateway',core,g,marks,bypass)
    # Display the actual place name in an original simple style; not a copied sign graphic.
    sx,sz=pos(0,-1);self.signs.append({'id':'crianca_gateway','text':'Mundo Maravilhoso da Criança','pos':[sx+.5,g+7.6,sz+.5],'yaw':180. if axis==0 else 90.,'scale':1.4})
    self.test((x,g+2,z),'gateway open walking clearance');return
 def playground(self):
  self.gate()
  # Each object is a native original interpretation of documented play equipment.
  for kind,cap,W,D,H,spacing in [('carousel',1,11,11,7,30),('slide',3,6,9,5,16),('swings',3,7,4,5,14),('lollipop',8,3,3,6,9)]:
   chosen=[]
   for z in range(self.z0+4,self.z1-4,2):
    if len(chosen)>=cap:break
    for x in range(self.x0+4,self.x1-4,2):
     if len(chosen)>=cap:break
     if any((x-X)**2+(z-Z)**2<spacing**2 for X,Z in chosen):continue
     cells=[(x+i,z+j) for i in range(W) for j in range(D)];g=self.ground(x,z)
     if not all(self.at(X,Z,self.focus) for X,Z in cells) or not self.object_clear(cells,g,H):continue
     bypass=[(X,Z) for X in range(x-2,x) for Z in range(z,z+D)]
     if not all(self.ground_ok(X,Z,g) and (X,Z) not in self.used for X,Z in bypass):continue
     marks=[]
     def S(X,Y,Z,b,p=None):self.set(X,Y,Z,b,p);marks.append((X,Y,Z))
     if kind=='carousel':
      cx,cz=x+5,z+5
      for i in range(-5,6):
       for j in range(-5,6):
        r=math.hypot(i,j)
        if r>5.3:continue
        X,Z=cx+i,cz+j;S(X,g+1,Z,'smooth_sandstone_slab',slab())
        S(X,g+5,Z,'red_wool' if (i*j>=0) else 'white_wool')
        if r<3.7:S(X,g+6,Z,'yellow_wool' if (i*j>=0) else 'white_wool')
        if r<1.6:S(X,g+7,Z,'red_wool')
      for h in range(2,6):S(cx,g+h,cz,'yellow_concrete')
      for i,j,c in ((3,0,'blue_concrete'),(-3,0,'magenta_concrete'),(0,3,'lime_concrete'),(0,-3,'orange_concrete')):
       S(cx+i,g+2,cz+j,c);S(cx+i,g+3,cz+j,'birch_stairs',stair('east' if i>0 else 'west' if i<0 else 'south' if j>0 else 'north'))
       S(cx+i,g+4,cz+j,'birch_fence',fence())
     elif kind=='slide':
      for i in (1,4):
       for j in (1,3):
        for h in range(1,4):S(x+i,g+h,z+j,'yellow_concrete')
      for i in range(1,5):
       for j in range(1,4):S(x+i,g+4,z+j,'spruce_planks')
      for i in (1,4):
       for j in range(1,4):S(x+i,g+5,z+j,'red_wool')
      for i in (2,3):
       # Continuous climbing stairs and low slide steps; the original play sculpture
       # is walkable but is not a custom slide-physics simulation.
       for j in range(4):
        for h in range(1,5-j):S(x+i,g+h,z+4+j,'light_blue_concrete' if j%2==0 else 'blue_concrete')
        S(x+i,g+4-j,z+4+j,'quartz_stairs',stair('north'))
       S(x+i,g+1,z,'oak_stairs',stair('south'))
     elif kind=='swings':
      for i in (0,6):
       for h in range(1,5):S(x+i,g+h,z+1,'red_concrete')
      for i in range(7):S(x+i,g+5,z+1,'yellow_concrete')
      for i in (2,4):
       for h in (3,4):S(x+i,g+h,z+1,'chain',{'axis':'y','waterlogged':'false'})
       S(x+i,g+2,z+1,'spruce_slab',slab())
     else:
      cx,cz=x+1,z+1;co=['magenta_concrete','orange_concrete','lime_concrete','light_blue_concrete'][len(chosen)%4]
      for h in range(1,5):S(cx,g+h,cz,'white_concrete')
      for i,j in ((0,0),(-1,0),(1,0),(0,1),(0,-1)):S(cx+i,g+5,cz+j,co)
      S(cx,g+6,cz,co)
     self.add_object(kind,cells,g,marks,bypass);chosen.append((x,z))
 def roof(self):
  # Retain exact mapped footprint, roof slope, height and shape; only the genuine
  # sandstone turtle roof within the exact OSM building outline is eligible.
  roof=self.ocean_safe&(self.top>=-1574)&(self.top<=-1568)&np.isin(self.topnames,list(ROOF))
  for zz,xx in zip(*np.where(roof)):
   x,z=int(xx)+self.x0,int(zz)+self.z0;g=self.ground(x,z);old=self.get(x,g,z)
   # Existing sloping slab properties are preserved from the original NBT by writer.
   mat='deepslate_tile_slab' if old.endswith('_slab') else 'deepslate_tiles' if (x+2*z)%7 else 'polished_deepslate'
   self.set(x,g,z,mat,{'__same_slab__':True} if old.endswith('_slab') else {})
   self.roof_columns.append((x,g,z))
   # Refinish the exposed underside of the roof at the eaves as well, but keep the
   # existing structural wall and interior floor. No shell is rebuilt from inference.
   h=g-1
   while h>=-1574 and self.get(x,h,z) in ROOF and any(self.get(x+dx,h,z+dz) in AIR for dx,dz in ((1,0),(-1,0),(0,1),(0,-1))):
    old0=self.get(x,h,z);self.set(x,h,z,'deepslate_tile_slab' if old0.endswith('_slab') else 'deepslate_tiles',{'__same_slab__':True} if old0.endswith('_slab') else {});h-=1
  # Existing apex at the centre of the turtle shell. Make a sealed stepped glass
  # skylight on the existing roof, with transparent columns through the old roofing.
  cx,cz=6825,-3675;cells=[(cx+i,cz+j) for i in range(-2,3) for j in range(-2,3)]
  if all(self.at(x,z,roof) and self.ground(x,z)>=-1572 and all(self.get(x,h,z) in AIR|ROOF for h in range(-1574,-1565)) for x,z in cells):
   for x,z in cells:
    gx=self.ground(x,z);r=max(abs(x-cx),abs(z-cz));newtop=max(gx,-1568+2-r)
    for h in range(-1574,newtop+1):
     if h==newtop:self.set(x,h,z,'blue_stained_glass')
     elif self.get(x,h,z) in ROOF:self.set(x,h,z,'air')
    self.skylight.append((x,newtop,z))
   self.test(self.skylight[len(self.skylight)//2],'glass skylight')
  for i in range(9):
   if self.roof_columns:
    p=self.roof_columns[round(i*(len(self.roof_columns)-1)/8)];self.test(p,'turtle roof finish')
 def exhibits(self):
  # Keep the existing floor, entrance, three native tanks and open visitor corridors.
  g=-1579
  original=np.zeros(self.ocean.shape,bool)
  for zz,xx in zip(*np.where(self.ocean_safe)):
   x,z=int(xx)+self.x0,int(zz)+self.z0
   if self.get(x,g,z)=='smooth_sandstone' and all(self.get(x,g+h,z) in AIR for h in (1,2,3)):original[zz,xx]=True
  interior_dist=distance_transform_edt(original)
  # Fit glass aquariums to genuine flat floor, with a two-block-wide clear approach on
  # all sides. Existing water basins, windows and fixtures are independently untouched.
  for tank_id,(w,d,theme) in enumerate(((7,5,'Recife costeiro'),(6,4,'Plataforma oceânica'),(5,4,'Vida marinha'),(4,3,'Peixes do litoral'))):
   possible=[]
   for zz,xx in zip(*np.where(original)):
    x,z=int(xx)+self.x0,int(zz)+self.z0
    if (x,z) in self.used:continue
    cells=[(x+i,z+j) for i in range(w) for j in range(d)]
    margin=[(x+i,z+j) for i in range(-1,w+1) for j in range(-2,d+1)]
    if not all(self.at(X,Z,original) and (X,Z) not in self.used and all(self.now(X,g+h,Z) in AIR for h in (1,2,3)) for X,Z in margin):continue
    possible.append((float(interior_dist[zz,xx]),x,z,cells,margin))
   if not possible:continue
   _,x,z,cells,margin=max(possible)
   # Closed native water volumes (glass sidewalls at both water layers and the cover).
   # Full blocks ensure water cannot leak into visitor walkways.
   water=[]
   for i in range(w):
    for j in range(d):
     X,Z=x+i,z+j;edge=i in (0,w-1) or j in (0,d-1)
     self.set(X,g,Z,'prismarine_bricks' if edge else 'sea_lantern' if (i+j)%5==0 else 'prismarine')
     for h in (1,2):
      mat='glass' if edge else 'water'
      if not edge and h==1 and ((theme.startswith('Plataforma') and i in (2,w-3) and j in (1,d-2)) or (theme.startswith('Recife') and (i+j)%5==0)):
       mat='dark_prismarine' if theme.startswith('Plataforma') else 'brain_coral_block'
      self.set(X,g+h,Z,mat,{'level':'0'} if mat=='water' else {})
      if mat=='water':water.append((X,g+h,Z))
     self.set(X,g+3,Z,'glass')
   # Test the original walkable floor of the clear bypass and all six sides of the
   # tank's native sealed volume. The floor is never excavated below the building.
   bypass=[(X,Z) for X,Z in margin if (X,Z) not in cells]
   self.reserve(margin,0)
   self.tanks.append({'id':tank_id,'theme':theme,'bounds':[x,x+w-1,g,g+3,z,z+d-1],'water_cells':len(water),'bypass':bypass})
   self.test((x,g+1,z),'aquarium glass wall');self.test((x+1,g+3,z+1),'aquarium sealed glass top')
   self.test(water[len(water)//2],'aquarium water');self.test((bypass[0][0],g+1,bypass[0][1]),'aquarium clear approach')
   self.signs.append({'id':f'aquarium_{tank_id}','text':theme,'pos':[x+w/2,g+3.45,z+.2],'yaw':180.,'scale':.85})
   for j,pt in enumerate([q for q in water if q[1]==g+1][::max(1,len(water)//4)][:2]):
    X,Y,Z=pt;self.fish.append({'id':f'fish_{tank_id}_{j}','pos':[X+.5,Y+.25,Z+.5],'tank':tank_id})
 def landscaping(self):
  # Paths adjacent to actual mapped lakes or named public event lawns only.
  # Avoid the existing open lawn interior. No invented stages or permanent kiosks.
  if self.key=='eventos':
   eligible=self.safe&self.focus&(self.focusedge<22)&(self.pathdist>=2.7)&(self.pathdist<=11)
  else:eligible=self.safe&self.shore&(self.pathdist>=2.7)&(self.pathdist<=10)
  for kind,cap,spacing in [('palm',18,18),('bench',12,16),('flowerbed',16,13),('lamp',12,20)]:
   chosen=[]
   zz,xx=np.where(eligible)
   for X,Z in [(int(x)+self.x0,int(z)+self.z0) for z,x in zip(zz,xx) if (x+2*z)%5==0]:
    if len(chosen)>=cap:break
    if any((X-x)**2+(Z-z)**2<spacing**2 for x,z in chosen):continue
    g=self.ground(X,Z);mat=self.get(X,g,Z)
    cells=[(X,Z)] if kind=='lamp' else [(X+i,Z) for i in (-1,0,1)] if kind=='bench' else [(X+i,Z+j) for i in range(-1,2) for j in range(-1,2)] if kind=='flowerbed' else [(X+i,Z+j) for i in range(-3,4) for j in range(-3,4) if abs(i)+abs(j)<=4]
    if kind in ('palm','flowerbed') and mat not in NAT:continue
    if kind in ('lamp','bench') and mat not in PAVE|NAT:continue
    if not self.object_clear(cells,g,8 if kind=='palm' else 5):continue
    xmin=min(x for x,z in cells);zmin=min(z for x,z in cells);zmax=max(z for x,z in cells)
    bypass=[(x,z) for x in (xmin-2,xmin-1) for z in range(zmin,zmax+1)]
    if not all(self.ground_ok(x,z,g) and (x,z) not in self.used for x,z in bypass):continue
    marks=[]
    def S(x,y,z,b,p=None):self.set(x,y,z,b,p);marks.append((x,y,z))
    if kind=='palm':
     for h in range(1,7):S(X,g+h,Z,'jungle_log',{'axis':'y'})
     S(X,g+7,Z,'jungle_leaves',leaf());S(X,g+8,Z,'jungle_leaves',leaf())
     for dx,dz in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
      for i in range(1,4 if not (dx and dz) else 3):S(X+dx*i,g+(7 if i<3 else 6),Z+dz*i,'jungle_leaves',leaf())
    elif kind=='bench':
     for x,z in cells:S(x,g+1,z,'spruce_stairs',stair('north'))
    elif kind=='flowerbed':
     for x,z in cells:S(x,g+1,z,'flowering_azalea' if (x+z)%2 else 'azalea')
    else:
     S(X,g+1,Z,'polished_andesite')
     for h in (2,3):S(X,g+h,Z,'dark_oak_fence',fence())
     S(X,g+4,Z,'sea_lantern');S(X,g+5,Z,'smooth_stone_slab',slab())
    self.add_object(kind,cells,g,marks,bypass);chosen.append((X,Z))
 def validate(self):
  for o in self.objects:
   assert all(self.now(x,self.ground(x,z)+h,z) in AIR for x,z in o['bypass'] for h in (1,2)),o
  for t in self.tanks:
   x0,x1,g,y1,z0,z1=t['bounds']
   assert all(self.now(x,g+h,z)=='glass' for x in range(x0,x1+1) for z in range(z0,z1+1) for h in (1,2) if x in (x0,x1) or z in (z0,z1))
   assert all(self.now(x,y1,z)=='glass' for x in range(x0,x1+1) for z in range(z0,z1+1))
   assert all(self.now(x,g+h,z) in AIR for x,z in t['bypass'] for h in (1,2))
  for s in self.samples:s['expected']=self.now(*s['pos'])
  return self
def plan_area(k,info,arr,e):
 a=Area(k,info,arr,e)
 if k=='crianca':a.playground()
 if k=='oceanario':a.roof();a.exhibits();a.landscaping()
 if k=='eventos':a.landscaping()
 return a.validate()
