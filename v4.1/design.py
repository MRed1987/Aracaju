"""Conservative native Orla improvements: real path, square and court footprints."""
import math,collections
import numpy as np
from scipy.ndimage import distance_transform_edt
from shapely.geometry import shape,Point
AIR={'air','cave_air','void_air','light'}
PAVE={'smooth_stone','light_gray_concrete','light_gray_concrete_powder','polished_andesite','stone_bricks','cracked_stone_bricks','andesite','stone','smooth_sandstone','sandstone','gravel','cobblestone','bricks','gray_terracotta','gray_concrete','gray_concrete_powder','white_concrete','white_concrete_powder','cyan_terracotta','polished_diorite','diorite','calcite','quartz_block','smooth_quartz','red_terracotta','red_concrete','red_concrete_powder','black_concrete','black_terracotta','yellow_terracotta','light_gray_terracotta','terracotta','orange_terracotta','brown_terracotta','green_terracotta','light_blue_terracotta','smooth_basalt','polished_blackstone','spruce_planks','oak_planks'}
NAT={'grass_block','dirt','coarse_dirt','sand','red_sand','podzol'}
FOUND=PAVE|NAT|{'deepslate','granite','polished_granite','red_sandstone','bedrock'}
def fence():return {'north':'false','south':'false','east':'false','west':'false','waterlogged':'false'}
def slab():return {'type':'bottom','waterlogged':'false'}
def stair(f):return {'facing':f,'half':'bottom','shape':'straight','waterlogged':'false'}
def leaf():return {'distance':'1','persistent':'true','waterlogged':'false'}
class Area:
 def __init__(self,key,info,arr,entities):
  self.key=key;self.info=info;self.v=arr['v'];self.names=list(arr['names']);self.y0,self.z0,self.x0=info['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.entities=entities
  for k in ('mask','path','cycle','plaza','recreation','pitch','road','building','protect','lock','wet','traffic','walk'):setattr(self,k,arr[k])
  self.plan={};self.objects=[];self.paved={};self.signs=[];self.samples=[];self.shops=[];self.courts=[];self.used=set()
  self.top=np.max(np.where(self.v>0,np.arange(self.v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0)+self.y0
  z,x=np.indices(self.top.shape);self.topnames=np.asarray(self.names)[self.v[np.maximum(0,self.top-self.y0),z,x]]
  # No rebuilding any bespoke landmark or entity envelope. Coarse legacy locks may be
  # opened ONLY on independently mapped existing hard public surface, never in landscape.
  self.exterior_exception=self.lock&(self.path|self.cycle|self.plaza|self.pitch)&np.isin(self.topnames,list(PAVE))&~self.protect&~self.building&~self.road&~self.wet
  self.protect=self.protect|(self.lock&~self.exterior_exception)
  self.safe=self.mask&~self.road&~self.building&~self.protect&~self.wet&(self.traffic>5.2)&(self.top>=-1585)&(self.top<=-1568)&np.isin(self.topnames,list(PAVE|NAT))
  for zz,xx in zip(*np.where(self.safe)):
   X,Z=int(xx)+self.x0,int(zz)+self.z0;g=int(self.top[zz,xx])
   if not all(self.get(X,g-i,Z) in FOUND for i in (1,2)) or not all(self.get(X,g+i,Z) in AIR for i in (1,2,3)):self.safe[zz,xx]=False
  self.path_dist=distance_transform_edt(~(self.path|self.cycle));self.edge=distance_transform_edt(self.plaza);self.clear=distance_transform_edt(self.safe)
 def idx(self,x,z):return z-self.z0,x-self.x0
 def inside(self,x,z):return self.x0<=x<self.x1 and self.z0<=z<self.z1
 def at(self,x,z,arr,default=False):return arr[self.idx(x,z)] if self.inside(x,z) else default
 def get(self,x,y,z):
  if not (self.inside(x,z) and self.y0<=y<self.y0+self.v.shape[0]):return 'missing'
  return self.names[int(self.v[y-self.y0,z-self.z0,x-self.x0])]
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def set(self,x,y,z,b,p=None):
  x,y,z=map(int,(x,y,z));assert self.at(x,z,self.safe),('unsafe',x,y,z,b)
  assert self.y0<=y<self.y0+self.v.shape[0]
  self.plan[x,y,z]=(b,p or {})
 def test(self,p,label):self.samples.append({'pos':list(map(int,p)),'label':label})
 def ground(self,x,z):return int(self.at(x,z,self.top,-9999))
 def reserve(self,cells,r=2):
  for x,z in cells:
   for dx in range(-r,r+1):
    for dz in range(-r,r+1):self.used.add((x+dx,z+dz))
 def ground_ok(self,x,z,g):
  return self.at(x,z,self.safe) and self.ground(x,z)==g and self.now(x,g,z) in FOUND and all(self.now(x,g+i,z) in AIR for i in (1,2))
 def paving(self):
  # Preserve original soil and dune contours. Refinish only verified existing hard paths/courts/squares.
  active=self.safe&(self.path|self.cycle|self.plaza)&~self.pitch&np.isin(self.topnames,list(PAVE))
  for zz,xx in zip(*np.where(active)):
   x,z=int(xx)+self.x0,int(zz)+self.z0;g=self.ground(x,z);old=self.get(x,g,z)
   # Existing wood boardwalk remains wood; do not convert it to concrete.
   if old.endswith('_planks'):mat='spruce_planks' if (x+z)%8==0 else 'oak_planks'
   elif self.cycle[zz,xx] and not self.path[zz,xx]:mat='red_terracotta' if (x+z)%11 else 'red_concrete'
   elif self.plaza[zz,xx]:
    # Subtle beach-toned granite grid with a contrasting band at plaza edge.
    mat='polished_andesite' if self.edge[zz,xx]<=1.5 or x%9==0 or z%9==0 else 'smooth_sandstone' if (x+z)%6==0 else 'polished_diorite'
   else:mat='smooth_stone' if (x+z)%7 else 'polished_andesite'
   if old!=mat:self.set(x,g,z,mat);self.paved[x,z]=g
 def court(self,f):
  # Refinish the actual existing marked court floor: keep all of its native white
  # lines, equipment, fences and roofs. Only mapped concrete or explicit clay surface.
  t=f['tags'];s=t.get('sport','');poly=shape(f['geometry'])
  if t.get('leisure')!='pitch' or s not in ('basketball','futsal','tennis','volleyball','soccer','multi') or t.get('surface') not in ('concrete','saibro') or poly.geom_type!='Polygon':return
  x0,z0,x1,z1=poly.bounds;cells=[]
  for z in range(max(self.z0,math.floor(z0)),min(self.z1,math.ceil(z1))):
   for x in range(max(self.x0,math.floor(x0)),min(self.x1,math.ceil(x1))):
    if poly.covers(Point(x+.5,z+.5)):cells.append((x,z))
  if len(cells)<150:return
  g=collections.Counter(self.ground(x,z) for x,z in cells).most_common(1)[0][0]
  usable=[(x,z) for x,z in cells if self.at(x,z,self.safe) and self.at(x,z,self.pitch) and self.at(x,z,self.walk,0)>2 and self.ground(x,z)==g and self.get(x,g,z) in PAVE]
  if len(usable)<.6*len(cells):return
  lines=[(x,z) for x,z in usable if self.get(x,g,z) in ('white_concrete','white_concrete_powder','quartz_block','calcite')]
  if len(lines)<15:return
  line_set=set(lines);floor=[(x,z) for x,z in usable if (x,z) not in line_set]
  if len(floor)<100:return
  mat='red_terracotta' if t['surface']=='saibro' else 'light_blue_terracotta' if s=='basketball' else 'green_terracotta'
  for x,z in floor:self.set(x,g,z,mat);self.paved[x,z]=g
  self.reserve(usable,1)
  self.courts.append({'osm_id':f['id'],'sport':s,'surface':t['surface'],'cells':len(floor),'preserved_existing_markings':len(lines),'ground':g})
  self.test((lines[len(lines)//2][0],g,lines[len(lines)//2][1]),'preserved sports court marking');self.test((floor[len(floor)//2][0],g,floor[len(floor)//2][1]),'sports court floor')
 def skatepark(self,f):
  t=f['tags']
  if t.get('sport')!='skateboard' or t.get('surface')!='concrete' or t.get('access')=='private':return
  poly=shape(f['geometry']);x0,z0,x1,z1=poly.bounds
  def fit(x,z,orient,kind):
   d,w=(8,5) if kind=='bank' else (7,5) if kind=='funbox' else (5,2) if kind=='ledge' else (5,1)
   g=self.ground(x,z);dx,dz=((1,0) if orient==0 else (0,1));ux,uz=dz,dx
   core=[(x+i*dx+j*ux,z+i*dz+j*uz) for i in range(d) for j in range(w)]
   margin=[(x+i*dx+j*ux,z+i*dz+j*uz) for i in range(-3,d+3) for j in range(-2,w+2)]
   if g not in (-1580,-1579,-1581):return False
   for X,Z in margin:
    if not self.at(X,Z,self.safe) or not self.at(X,Z,self.pitch) or not poly.covers(Point(X+.5,Z+.5)) or (X,Z) in self.used or self.ground(X,Z)!=g or self.at(X,Z,self.walk,0)<3 or self.get(X,g,Z) not in PAVE or not all(self.now(X,g+h,Z) in AIR for h in (1,2,3,4)):return False
   face=('west','north')[orient];rev=('east','south')[orient]
   marks=[]
   def S(X,Y,Z,b,p=None):self.set(X,Y,Z,b,p);marks.append((X,Y,Z))
   # All ramps use native stairs and half-blocks, not an asserted skating simulation.
   for i in range(d):
    for j in range(w):
     X,Z=x+i*dx+j*ux,z+i*dz+j*uz
     if kind in ('bank','funbox'):
      half=([1,2,3,4,5,6,6,6] if kind=='bank' else [1,2,3,3,3,2,1])[i]
      for Y in range(1,half//2+1):S(X,g+Y,Z,'smooth_stone')
      if half%2:S(X,g+half//2+1,Z,'smooth_stone_slab',slab())
     elif kind=='ledge':S(X,g+1,Z,'smooth_stone_slab',slab())
     else:
      S(X,g+1,Z,'iron_bars',{'north':'true' if orient else 'false','south':'true' if orient else 'false','east':'false' if orient else 'true','west':'false' if orient else 'true','waterlogged':'false'})
   bypass=[(X,Z) for X,Z in margin if (X,Z) not in core]
   self.reserve(margin,2);self.objects.append({'kind':'skate_'+kind,'osm_id':f['id'],'cells':core,'ground':g,'marks':marks,'bypass':bypass})
   self.test(marks[0],'skate '+kind+' native block');self.test((bypass[0][0],g+1,bypass[0][1]),'skate clear bypass')
   return True
  # Distribute features only within the surveyed concrete skate polygon, while leaving large
  # clear circulation strips around each. Existing obstacles and model entities are untouched.
  for kind,cap in [('bank',3),('funbox',3),('ledge',4),('rail',3)]:
   chosen=[]
   for z in range(max(self.z0,math.floor(z0)+3),min(self.z1,math.ceil(z1)-3),3):
    for x in range(max(self.x0,math.floor(x0)+3),min(self.x1,math.ceil(x1)-3),3):
     if len(chosen)>=cap:break
     if any((x-X)**2+(z-Z)**2<18**2 for X,Z in chosen):continue
     if fit(x,z,(x+z)%2,kind):chosen.append((x,z))
    if len(chosen)>=cap:break
 def furniture_at(self,kind,x,z,orient):
  g=self.ground(x,z);dx,dz=((1,0) if orient==0 else (0,1))
  cells=[(x,z)]
  if kind=='bench':cells=[(x+i*dx,z+i*dz) for i in (-1,0,1)]
  if kind=='planter':cells=[(x+i*dx,z+i*dz) for i in (-1,0,1)]
  if kind=='palm':cells=[(x+i,z+j) for i in range(-3,4) for j in range(-3,4) if abs(i)+abs(j)<=4]
  # Furniture occupies designated open squares or recreation grounds, not paths, cycleways or pitches.
  for X,Z in cells:
   if not self.at(X,Z,self.safe) or not (self.at(X,Z,self.plaza) or self.at(X,Z,self.recreation)) or self.at(X,Z,self.pitch) or self.at(X,Z,self.path_dist,0)<2.7 or self.at(X,Z,self.walk,0)<3.0 or (X,Z) in self.used:return False
   if not all(self.now(X,g+h,Z) in AIR for h in range(1,10 if kind=='palm' else 6)):return False
   if kind!='palm' and self.ground(X,Z)!=g:return False
  if kind=='palm' and self.get(x,g,z) not in NAT|PAVE:return False
  if kind=='palm' and self.get(x,g,z) in PAVE and not all(self.at(X,Z,self.plaza) and self.ground(X,Z)==g for X,Z in cells):return False
  if kind!='palm' and not all(self.get(X,g,Z) in PAVE for X,Z in cells):return False
  # Verify a two-block-wide unobstructed bypass alongside each object.
  xmin=min(X for X,Z in cells);xmax=max(X for X,Z in cells);zmin=min(Z for X,Z in cells);zmax=max(Z for X,Z in cells)
  bypasses=[[(X,Z) for X in range(xmin-2,xmin) for Z in range(zmin,zmax+1)],[(X,Z) for X in range(xmax+1,xmax+3) for Z in range(zmin,zmax+1)],[(X,Z) for X in range(xmin,xmax+1) for Z in range(zmin-2,zmin)],[(X,Z) for X in range(xmin,xmax+1) for Z in range(zmax+1,zmax+3)]]
  bypass=next((c for c in bypasses if all(self.ground_ok(X,Z,g) and (X,Z) not in self.used for X,Z in c)),None)
  if not bypass:return False
  marks=[]
  def S(X,Y,Z,b,p=None):self.set(X,Y,Z,b,p);marks.append((X,Y,Z))
  if kind=='lamp':
   S(x,g+1,z,'polished_andesite');S(x,g+2,z,'dark_oak_fence',fence());S(x,g+3,z,'dark_oak_fence',fence());S(x,g+4,z,'sea_lantern');S(x,g+5,z,'smooth_stone_slab',slab())
  elif kind=='bench':
   f='north' if orient==0 else 'west'
   for X,Z in cells:S(X,g+1,Z,'spruce_stairs',stair(f))
  elif kind=='planter':
   for i,(X,Z) in enumerate(cells):
    S(X,g+1,Z,'smooth_sandstone');S(X,g+2,Z,'flowering_azalea' if i!=1 else 'azalea')
  else:
   # Native persistent leaves, arched radiating fronds. Original stylization, not exact tree survey.
   if self.get(x,g,z) in PAVE:
    for i in (-1,0,1):
     for j in (-1,0,1):
      S(x+i,g+1,z+j,'smooth_sandstone' if i or j else 'dirt')
    for h in range(2,7):S(x,g+h,z,'jungle_log',{'axis':'y'})
   else:
    for h in range(1,7):S(x,g+h,z,'jungle_log',{'axis':'y'})
   S(x,g+7,z,'jungle_leaves',leaf());S(x,g+8,z,'jungle_leaves',leaf())
   for DX,DZ in ((1,0),(0,1),(-1,0),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)):
    for i in range(1,4 if not (DX and DZ) else 3):
     h=7 if i<=2 else 6 if i==3 else 5
     S(x+DX*i,g+h,z+DZ*i,'jungle_leaves',leaf())
     if i==2 and not DX*DZ:S(x+DX*i+DZ,g+h,z+DZ*i+DX,'jungle_leaves',leaf())
  self.reserve(cells,3 if kind=='palm' else 2);self.reserve(bypass,0)
  self.objects.append({'kind':kind,'cells':[[X,Z] for X,Z in cells],'ground':g,'marks':marks,'bypass':bypass})
  self.test(marks[0],kind+' native block');self.test((bypass[0][0],g+1,bypass[0][1]),kind+' clear bypass')
  return True
 def furniture(self):
  natural=np.isin(self.topnames,list(NAT));hard=np.isin(self.topnames,list(PAVE));public=self.safe&(self.plaza|self.recreation)&~self.pitch&(self.path_dist>3.5)&(self.walk>3.0)
  for kind,rule,spacing,cap in [('palm',public&(natural|(hard&self.plaza)),18,18),('lamp',public&hard,16,24),('bench',public&hard,13,22),('planter',public&hard,16,18)]:
   chosen=[]
   # Candidate positions in a deterministic staggered grid; choose nearby eligible positions.
   zz,xx=np.where(rule);seed=[(int(x)+self.x0,int(z)+self.z0) for z,x in zip(zz,xx) if (x+2*z)%7==0]
   seed.sort(key=lambda c:(c[1]//spacing,c[0]//spacing,(c[0]*73+c[1]*29)%211))
   for x,z in seed:
    if len(chosen)>=cap:break
    if any((x-X)**2+(z-Z)**2<spacing**2 for X,Z in chosen):continue
    if self.furniture_at(kind,x,z,(x+z)%2):chosen.append((x,z))
 def validate(self):
  for o in self.objects:
   g=o['ground']
   assert all(self.now(x,g+h,z) in AIR for x,z in o['bypass'] for h in (1,2)),o
  for s in self.samples:s['expected']=self.now(*s['pos'])
  return self
def plan_area(k,info,arr,e):
 a=Area(k,info,arr,e);a.paving()
 for f in info['features']:
  a.court(f);a.skatepark(f)
 a.furniture();return a.validate()
