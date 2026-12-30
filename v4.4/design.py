"""Public coastal architecture. All volume changes bounded by verified native shell components."""
import math,collections,importlib.util
from pathlib import Path
import numpy as np
from scipy.ndimage import label,binary_erosion,distance_transform_edt
P=Path(__file__).resolve().parent
p=P.parent/('v4.3' if (P.parent/'v4.3').exists() else 'v43')/'design.py'
spec=importlib.util.spec_from_file_location('d43',p);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
AIR=old.AIR;FLOOR=old.FLOOR|{'gray_concrete_powder','light_gray_concrete_powder','polished_blackstone','quartz_block','smooth_sandstone'}
LABELS={'passarela':'Passarela do Artesão','vidam':'Vidam Hotel Aracaju','tropical':'Tropical Praia Hotel','salebrasa':'Sal e Brasa Churrascaria'}
class Site:
 def __init__(self,k,r,d,e):
  self.key=k;self.info=r;self.v=d['v'];self.names=list(d['names']);self.y0,self.z0,self.x0=r['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.entities=e
  for key in ('mask','core','protect','traffic','walk','fringe','other'):setattr(self,key,d[key])
  self.plan={};self.objects=[];self.signs=[];self.samples=[];self.metadata={};self.facade=[];self.retire=r['retire'];self.g={'passarela':-1580,'vidam':-1575,'tropical':-1578,'salebrasa':-1579}[k]
  self.shell=self.component({'passarela':-1575,'vidam':-1557,'tropical':-1559,'salebrasa':-1567}[k])
  self.edge=self.shell&~binary_erosion(self.shell,iterations=1)
  self.inner=self.shell&~self.edge
  self.allowed=self.shell&~self.other&(self.traffic>5.2)
  assert np.all(self.shell<=self.fringe) and np.all(self.shell<=self.allowed)
  self.metadata['native_shell_cells']=int(self.shell.sum());self.metadata['mapped_cells']=int(self.mask.sum());self.metadata['verified_fringe_shell_cells']=int((self.shell&~self.mask).sum())
 def idx(self,x,z):return z-self.z0,x-self.x0
 def inside(self,x,z):return self.x0<=x<self.x1 and self.z0<=z<self.z1
 def at(self,x,z,ar):return self.inside(x,z) and bool(ar[self.idx(x,z)])
 def get(self,x,y,z):
  if not (self.inside(x,z) and self.y0<=y<self.y0+self.v.shape[0]):return 'missing'
  return str(self.names[int(self.v[y-self.y0,z-self.z0,x-self.x0])])
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def coords(self,ar):return [(int(xx)+self.x0,int(zz)+self.z0) for zz,xx in zip(*np.where(ar))]
 def component(self,y):
  ar=self.v[y-self.y0]>0;ll,_=label(ar);cs=collections.Counter(ll[self.mask&ar]);i=cs.most_common(1)[0][0];q=ll==i
  assert i>0 and (q&self.mask).sum()>=self.mask.sum()*.98,(self.key,y,cs)
  return q
 def set(self,x,y,z,b,p=None):
  x,y,z=map(int,(x,y,z));assert self.at(x,z,self.allowed) and self.y0<=y<self.y0+self.v.shape[0],(self.key,x,y,z,b)
  self.plan[x,y,z]=(b,p or {})
 def test(self,p,label):self.samples.append({'pos':list(map(int,p)),'label':label})
 def sign(self,id,text,x,y,z,yaw=0,scale=1.):
  self.signs.append({'id':self.key+'_'+str(id),'text':text,'pos':[float(x),float(y),float(z)],'yaw':float(yaw),'scale':float(scale)})
 def walkmap(self,y):
  # Ground surfaces, step-height movement, and existing openable doors/carpets.
  j=y-self.y0;floors=np.isin(self.names,list(FLOOR));passage=np.array([b in AIR or b.endswith('_door') or b.endswith('_carpet') for b in self.names])
  area=floors[self.v[j]]&passage[self.v[j+1]]&passage[self.v[j+2]]
  for x,Y,z in self.plan:
   if y<=Y<=y+2:
    area[self.idx(x,z)]=self.now(x,y,z) in FLOOR and all(self.now(x,y+h,z) in AIR or self.now(x,y+h,z).endswith(('_door','_carpet')) for h in (1,2))
  return area
 def outside(self,y):
  ll,_=label(self.walkmap(y));ids=np.unique(np.r_[ll[0],ll[-1],ll[:,0],ll[:,-1]]);return np.isin(ll,ids[ids>0])
 def recolor(self,x,y,z,b):
  # Only full-cube material swaps. Occupancy and original display locations unchanged.
  cur=self.get(x,y,z)
  assert cur in {'stone_bricks','bricks','light_gray_concrete','gray_concrete','white_concrete','smooth_sandstone','sandstone','polished_andesite','polished_diorite','andesite','quartz_block','gray_stained_glass','glass','terracotta','red_terracotta','light_gray_stained_glass'}
  if cur!=b:self.set(x,y,z,b);self.facade.append((x,y,z))
 def passarela(self):
  g=self.g;assert self.retire and not (self.shell&self.protect).any()
  # Four-storey generic shell is contradicted by references. The connected
  # floor/roof component matches all mapped footprint cells and fringe.
  for x,z in self.coords(self.shell):
   for y in range(g+1,-1562):
    if self.get(x,y,z) not in AIR:self.set(x,y,z,'air')
  self.metadata['cleared_old_shell_blocks']=len(self.plan)
  # Local metre frame aligned with surveyed long axis, not arbitrary cardinal grid.
  a=np.asarray([7018.72013926986,-3800.544531054087]);b=np.asarray([7088.192533576316,-3902.3092937935353]);u=(b-a)/np.linalg.norm(b-a);v=np.array([-u[1],u[0]]);L=float(np.linalg.norm(b-a))
  uv={}
  for x,z in self.coords(self.shell):
   q=np.array([x+.5,z+.5])-a;U=float(q@u);V=float(q@v);uv[x,z]=(U,V)
   # Reference cobbled promenade with a continuous turned stone border.
   p='polished_andesite' if abs(V)<3.15 else 'stone_bricks' if abs(V)<4.0 else 'smooth_sandstone'
   self.set(x,g,z,p)
  # Two rows of 45 compact booths, a continuously open central passage; design
  # count is a raster adaptation rather than a surveyed count of real businesses.
  num=45;start=5.1;length=L-10.2;pitch=length/num
  goods=['white_wool','red_wool','orange_terracotta','brown_terracotta','cyan_wool','yellow_terracotta','hay_block','bookshelf','pink_wool','blue_terracotta']
  groups={}
  for side in (-1,1):
   for i in range(num):
    lo=start+i*pitch;hi=lo+pitch
    cs=[(x,z) for (x,z),(U,V) in uv.items() if lo<=U<hi and 4.1<=side*V<=8.4 and self.at(x,z,self.mask)]
    assert len(cs)>=7,(side,i,len(cs))
    front=sorted(cs,key=lambda p:side*uv[p][1]);rear=sorted(cs,key=lambda p:-side*uv[p][1])
    # Rear bright yellow wall, shelf and real displayed goods, roof above
    # every cell; the front strip remains physically open at foot/head height.
    back=[p for p in cs if side*uv[p][1]>=7.15]
    if not back:back=rear[:2]
    for x,z in back:
     self.set(x,g+1,z,'yellow_concrete');self.set(x,g+2,z,'yellow_concrete');self.set(x,g+3,z,'yellow_concrete')
    shelf=[p for p in cs if 5.85<=side*uv[p][1]<7.15]
    if not shelf:shelf=[p for p in rear if p not in back][:1]
    for j,(x,z) in enumerate(shelf):
     self.set(x,g+1,z,'spruce_planks');self.set(x,g+2,z,goods[(i+j+side*2)%len(goods)])
    for x,z in cs:
     U,V=uv[x,z];self.set(x,g+4,z,'yellow_wool' if side*V<7.7 else 'white_wool')
    # A canopy lamp on actual solid shelf at a regular interval.
    if i%5==0 and shelf:
     x,z=shelf[0];self.set(x,g+2,z,'smooth_sandstone');self.set(x,g+3,z,'lantern',old.lantern())
    opens=[p for p in front if self.now(p[0],g+1,p[1]) in AIR and self.now(p[0],g+2,p[1]) in AIR]
    assert opens,(side,i)
    # Each standardized module has a separate raised tent ridge and a slim
    # bamboo front post; confirm that at least one open approach remains.
    for x,z in cs:
     U,V=uv[x,z]
     if lo+.64<=U<hi-.64 and 5.2<=side*V<7.2:self.set(x,g+5,z,'yellow_wool')
    if len(opens)>=3:
     post=max(opens,key=lambda p:uv[p][0])
     for h in (1,2,3):self.set(post[0],g+h,post[1],'bamboo_fence',old.fence())
     opens.remove(post)
    groups[side,i]={'kind':'standard_yellow_booth','cells':cs,'ground':g,'bypass':opens,'side':side,'booth':i+1}
    self.objects.append(groups[side,i])
    if i%5==0:
     x,z=front[0];self.sign(i+1 if side==1 else 100+i,' · '.join(('Artesanato', ['Rendas','Cerâmica','Madeira','Bijuterias','Lembranças'][i//5%5])),x+.5,g+3.1,z+.5,math.degrees(math.atan2(side*v[0],-side*v[1])),.61)
  # White welcoming portal across the southern pedestrian entry, with reference-informed sign.
  arch=[]
  for (x,z),(U,V) in uv.items():
   if 1.3<=U<3.2 and abs(V)<=5.3:
    if 4.1<=abs(V)<=5.3:
     for h in range(1,7):self.set(x,g+h,z,'white_concrete');arch.append((x,g+h,z))
    for h in (6,):self.set(x,g+h,z,'white_concrete');arch.append((x,g+h,z))
  assert len(arch)>30
  X,Z=a+u*1.6;self.sign('arch','PASSARELA DO ARTESÃO',X,g+5.25,Z,math.degrees(math.atan2(u[0],-u[1])),1.55)
  # Verify open sky/air throughout central promenade, uninterrupted two-wide
  # passage, and outside connectivity of every individual booth.
  clear=self.outside(g);assert clear.any()
  for o in self.objects:
   assert any(self.at(x,z,clear) for x,z in o['bypass']),('inaccessible booth',o['booth'],o['side'])
   p=o['cells'][0];self.test((p[0],g+4,p[1]),'yellow booth canopy')
   q=next(p for p in o['bypass'] if self.at(*p,clear));self.test((q[0],g+1,q[1]),'booth clear access')
  sky_count=0
  for (x,z),(U,V) in uv.items():
   if 5<=U<L-5 and abs(V)<3.0:
    assert all(self.now(x,y,z) in AIR for y in range(g+1,-1562)),('blocked passage',x,z)
    sky_count+=1
  assert sky_count>500
  self.test(arch[-1],'white arch');self.metadata.update({'new_yellow_booths':len(self.objects),'parallel_rows':2,'exterior_connected_booths':len(self.objects),'open_sky_promenade_cells':sky_count,'arch_blocks':len(set(arch)),'promenade_length_m':round(L,1)})
 def hotel_facade(self):
  k=self.key;g=self.g;edge=self.shell&~binary_erosion(self.shell,iterations=2)
  # Preserve real volumes, windows, existing models, doorways; color only
  # native generic masonry and existing glazing in verified shell columns.
  for x,z in self.coords(edge):
   for y in range(g+1,(-1557 if k=='vidam' else -1558)):
    cur=self.get(x,y,z)
    if k=='tropical':
     stripe=(math.floor((x*.82+z*.56)/3)%5==0)
     if cur in ('bricks','smooth_sandstone','sandstone') or (cur=='stone_bricks' and y in (-1572,-1568,-1564)):
      self.recolor(x,y,z,'blue_concrete' if stripe else 'white_concrete')
     elif cur=='gray_stained_glass' and stripe:self.recolor(x,y,z,'blue_stained_glass')
     elif cur=='gray_stained_glass':self.recolor(x,y,z,'light_blue_stained_glass')
    else:
     if cur in ('light_gray_concrete','gray_concrete') and y>=g+1:
      self.recolor(x,y,z,'white_concrete' if cur=='light_gray_concrete' else 'smooth_sandstone')
     elif cur=='gray_stained_glass':self.recolor(x,y,z,'light_gray_stained_glass')
  self.metadata['facade_material_blocks']=len(self.facade)
  # Native label above the known pre-existing access door, no new geometry
  # covering previous facade models or traffic routes.
  if k=='tropical':self.sign('name','TROPICAL PRAIA HOTEL',7125.12,-1574.0,-4320.5,-90.,1.15)
  else:self.sign('name','VIDAM HOTEL',6809.85,-1571.0,-3936.5,90.,1.3)
 def vidam_roof(self):
  roof=-1557
  assert self.component(roof).sum()==self.shell.sum()
  assert all(e['pos'][1]<roof-1 or not self.at(math.floor(e['pos'][0]),math.floor(e['pos'][2]),self.shell) for e in self.entities)
  # Original generator's steep masonry roof is inconsistent with the real
  # modern hotel with rooftop restaurant. Replace only roof, not any guest floor.
  oldcount=0
  for x,z in self.coords(self.shell):
   for y in range(roof+1,-1548):
    b=self.get(x,y,z)
    if b not in AIR:
     assert b in {'bricks','brick_slab','light_gray_concrete','gray_stained_glass'},(x,y,z,b)
     self.set(x,y,z,'air');oldcount+=1
   self.set(x,roof,z,'smooth_stone')
   if self.at(x,z,self.edge):
    self.set(x,roof+1,z,'white_concrete');self.set(x,roof+2,z,'light_gray_stained_glass')
  # Actual ladder location and solid backing checked in the saved top floor.
  x,z=6867,-3965
  assert self.get(x,roof-2,z)=='ladder' and self.get(x,roof-2,z-1)=='light_gray_concrete'
  for y in range(roof-1,roof+2):
   self.set(x,y,z-1,'white_concrete');self.set(x,y,z,'ladder',{'facing':'south','waterlogged':'false'})
  self.set(x,roof+2,z-1,'white_concrete')
  assert self.now(x,roof+1,z+1) in AIR and self.now(x,roof+2,z+1) in AIR
  self.test((x,roof,z),'extended existing ladder access');self.test((x,roof+1,z),'rooftop ladder landing')
  safe=binary_erosion(self.shell,iterations=3);reserve=set()
  for X,Z in self.coords(safe):
   if len(self.objects)>=18:break
   if X%5 or Z%5 or math.hypot(X-x,Z-z)<5:continue
   cells=[(X+i,Z+j) for i in (-1,0,1) for j in (-1,0,1)]
   if any(not self.at(a,b,safe) or (a,b) in reserve or self.now(a,roof+1,b) not in AIR for a,b in cells):continue
   for a,b in cells:reserve.add((a,b))
   self.set(X,roof+1,Z,'dark_oak_fence',old.fence());self.set(X,roof+2,Z,'spruce_slab',{'type':'top','waterlogged':'false'});self.set(X,roof+3,Z,'lantern',old.lantern())
   for dx,dz,f in [(-1,0,'east'),(1,0,'west'),(0,-1,'south'),(0,1,'north')]:self.set(X+dx,roof+1,Z+dz,'oak_stairs',old.stair(f))
   self.objects.append({'kind':'rooftop_dining_group','cells':cells,'ground':roof,'bypass':[(X-1,Z-1),(X+1,Z+1)]})
   self.test((X,roof+1,Z),'native rooftop table')
  # An original sheltered rooftop bar (not exact private restaurant layout).
  candidates=[]
  for X,Z in self.coords(safe):
   cs=[(X+i,Z+j) for i in range(8) for j in range(5)]
   if all(self.at(a,b,safe) and (a,b) not in reserve and self.now(a,roof+1,b) in AIR for a,b in cs):candidates.append((X,Z,cs))
  if candidates:
   X,Z,cs=candidates[len(candidates)//2]
   for i in range(8):
    for j in range(5):
     self.set(X+i,roof+4,Z+j,'white_concrete')
     if j==4:self.set(X+i,roof+1,Z+j,'dark_oak_planks');self.set(X+i,roof+2,Z+j,'bookshelf')
     if j==0:self.set(X+i,roof+1,Z+j,'smooth_quartz')
   for i in (0,7):
    for j in (0,4):self.set(X+i,roof+2,Z+j,'white_concrete');self.set(X+i,roof+3,Z+j,'white_concrete')
   self.sign('sky','SKY · RESTAURANTE',X+4.,roof+3.1,Z+.5,180.,1.0)
   self.objects.append({'kind':'rooftop_bar','cells':cs,'ground':roof,'bypass':[(X+3,Z+1)]})
   self.test((X,roof+4,Z),'rooftop shelter')
  # Independently verify free roof cells connect from the physical shaft landing.
  w=self.walkmap(roof);ll,_=label(w);id=ll[self.idx(x,z+1)];assert id>0
  for o in self.objects:assert any(ll[self.idx(a,b)]==id for a,b in o['bypass']),o
  self.metadata.update({'pitched_roof_blocks_removed':oldcount,'roof_deck_cells':int(self.shell.sum()),'roof_dining_groups':sum(o['kind']=='rooftop_dining_group' for o in self.objects),'roof_bar':sum(o['kind']=='rooftop_bar' for o in self.objects),'verified_rooftop_access':True})
 def restaurant(self):
  g=self.g;roof=g+5
  assert all(e['pos'][1]<roof or not self.at(math.floor(e['pos'][0]),math.floor(e['pos'][2]),self.shell) for e in self.entities)
  # Reference street view is a low red fascia steakhouse. Replace the two
  # inferred upper floors, leave the original public ground-floor dining shell.
  removed=0
  for x,z in self.coords(self.shell):
   for y in range(roof+1,-1563):
    b=self.get(x,y,z)
    if b not in AIR:
     self.set(x,y,z,'air');removed+=1
   if self.get(x,roof,z) not in AIR:
    self.set(x,roof,z,'red_concrete' if self.at(x,z,self.edge) else 'gray_concrete')
   if self.at(x,z,self.edge):
    # red fascia rises only over existing roof footprint
    if self.now(x,roof,z) not in AIR:self.set(x,roof+1,z,'red_concrete')
    for y in (g+3,g+4):
     if self.get(x,y,z)=='white_concrete':self.recolor(x,y,z,'red_concrete')
  # Actual native ground floor fit: preserve earlier furniture and displays.
  a=old.Area('salebrasa',self.info,{'v':self.v,'names':np.array(self.names),'mask':self.mask,'core':self.core,'protect':self.protect,'traffic':self.traffic,'walk':self.walk},self.entities)
  assert a.g==g
  a.slots('table_group',3,3,3,10);a.slots('food_stall',4,3,3,4)
  a.verify()
  for p,b in a.plan.items():
   assert p not in self.plan;self.set(*p,*b)
  self.objects+=a.objects;self.samples+=a.samples;self.signs+=a.signs
  # Actual original birch door is retained; source footage shows red fascia.
  self.sign('name','SAL E BRASA',7202.9,g+5.25,-4207.5,90.,1.25)
  self.metadata.update({'removed_generic_upper_floor_blocks':removed,'new_dining_groups':sum(o['kind']=='table_group' for o in self.objects),'new_food_counters':sum(o['kind']=='food_stall' for o in self.objects),'verified_ground_floor_access':len(self.objects)})
 def verify(self):
  assert len(self.plan)>0
  for x,y,z in self.plan:assert self.at(x,z,self.allowed)
  # Test every material + representative facade samples; exact block-state audit
  # and full region re-encoding performed independently in the builder.
  for b in sorted(set(b for b,p in self.plan.values())):
   pos=next(p for p,(mat,props) in self.plan.items() if mat==b);self.test(pos,'native material '+b)
  if self.facade:
   for i in np.linspace(0,len(self.facade)-1,min(12,len(self.facade)),dtype=int):self.test(self.facade[int(i)],'reference-informed facade')
  self.metadata['plan_cells']=len(self.plan)
def plan_area(k,r,d,e):
 a=Site(k,r,d,e)
 if k=='passarela':a.passarela()
 elif k=='vidam':a.hotel_facade();a.vidam_roof()
 elif k=='tropical':a.hotel_facade()
 else:a.restaurant()
 a.verify();return a
