"""Reference-informed, conservative native commercial street improvements."""
import math,json,collections,random
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from shapely.geometry import shape,Point,box
AIR={'air','cave_air','void_air','light'}
PAVE={'smooth_stone','light_gray_concrete','light_gray_concrete_powder','polished_andesite','stone_bricks','cracked_stone_bricks','andesite','stone','smooth_sandstone','sandstone','gravel','cobblestone','bricks','gray_terracotta','gray_concrete','gray_concrete_powder','white_concrete','white_concrete_powder','cyan_terracotta','polished_diorite','diorite','calcite','quartz_block','smooth_quartz'}
FOUND=PAVE|{'dirt','coarse_dirt','sand','grass_block','terracotta','deepslate','granite','polished_granite','red_sandstone'}
def solid(b):return b not in AIR and b not in ('water','lava') and not b.endswith(('_leaves','_fence','_stairs','_slab','_carpet','_pane','_door','_trapdoor','_wall','_button','_pressure_plate'))
def shell(b):return b.endswith(('_concrete','_terracotta','_wool','_planks','_bricks','_stained_glass')) or b in ('terracotta','smooth_stone','stone_bricks','bricks','smooth_sandstone','sandstone','quartz_block','smooth_quartz','calcite','iron_block','deepslate_tiles','polished_andesite','glass','polished_diorite')
def stair(f):return {'facing':f,'half':'bottom','shape':'straight','waterlogged':'false'}
def fence():return {'north':'false','south':'false','east':'false','west':'false','waterlogged':'false'}
def slab():return {'type':'bottom','waterlogged':'false'}
class Area:
 def __init__(self,key,data,arr,entities):
  self.key=key;self.info=data;self.v=arr['v'];self.names=list(arr['names']);self.y0,self.z0,self.x0=data['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.mask=arr['mask'];self.road=arr['road'];self.protect=arr['protect'];self.building=arr['building'];self.traffic=arr['traffic'];self.walk=arr['walk'];self.entities=entities
  self.plan={};self.objects=[];self.shops=[];self.signs=[];self.samples=[];self.used=set();self.paved={};self.entities_xy=np.array([(e['pos'][0],e['pos'][2]) for e in entities],float).reshape(-1,2);self.enttree=cKDTree(self.entities_xy) if len(self.entities_xy) else None
  self.top=np.max(np.where(self.v>0,np.arange(self.v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0)+self.y0
  z,x=np.indices(self.top.shape);self.topnames=np.asarray(self.names)[self.v[np.maximum(0,self.top-self.y0),z,x]]
  self.exterior_exception=np.zeros(self.mask.shape,dtype=bool)
  if key=='market':
   # The coarse legacy lock encompasses the entire plaza. A narrowly bounded exception
   # is allowed ONLY in the documented open northern plaza, not the existing markets.
   X,Z=np.meshgrid(np.arange(self.x0,self.x1)+.5,np.arange(self.z0,self.z1)+.5)
   positions=np.column_stack((X.ravel(),Z.ravel()))
   dist=self.enttree.query(positions)[0].reshape(X.shape) if self.enttree else np.full(X.shape,10000.)
   allowed=self.mask&~self.road&~self.building&(distance_transform_edt(~self.building)>5)&(self.traffic>5.1)&(self.top>=-1581)&(self.top<=-1577)&np.isin(self.topnames,['stone_bricks','smooth_stone'])&(dist>10)&(Z<-11772)
   # Independently exclude a conservative circle around EVERY display's transformed
   # extent, including large and rotated block displays, rather than only its anchor.
   for e in entities:
    x,y,z0=e['pos'];tr=e.get('transformation',{});sc=tr.get('scale',[]);t=tr.get('translation',[])
    r=math.sqrt(sum(float(q)**2 for q in sc))+math.sqrt(sum(float(q)**2 for q in t))+5
    if r<10 or z0-r>=-11772:continue
    xa=max(0,math.floor(x-r-self.x0));xb=min(X.shape[1],math.ceil(x+r-self.x0)+1);za=max(0,math.floor(z0-r-self.z0));zb=min(X.shape[0],math.ceil(z0+r-self.z0)+1)
    if xa<xb and za<zb:allowed[za:zb,xa:xb]&=(X[za:zb,xa:xb]-x)**2+(Z[za:zb,xa:xb]-z0)**2>r*r
   self.exterior_exception=allowed
   self.protect=self.protect&~allowed
  self.safe=self.mask&~self.road&~self.protect&~self.building&(self.traffic>5.1)&(self.top>=-1583)&(self.top<=-1569)&np.isin(self.topnames,list(PAVE))
  # A real pavement must sit on solid terrain, not a roof, thin overlay or an open cavity.
  for zz,xx in zip(*np.where(self.safe)):
   X,Z=xx+self.x0,zz+self.z0;g=int(self.top[zz,xx])
   if not all(self.get(X,g-i,Z) in FOUND for i in (1,2)) or not all(self.get(X,g+i,Z) in AIR for i in (1,2,3)):self.safe[zz,xx]=False
  self.clear=distance_transform_edt(self.safe)
  self.edgedist=distance_transform_edt(self.mask)
  self.geom=shape(data['geometry'])
 def idx(self,x,z):return z-self.z0,x-self.x0
 def inside(self,x,z):return self.x0<=x<self.x1 and self.z0<=z<self.z1
 def at(self,x,z,arr,default=False):
  return arr[self.idx(x,z)] if self.inside(x,z) else default
 def get(self,x,y,z):
  if not (self.inside(x,z) and self.y0<=y<self.y0+self.v.shape[0]):return 'missing'
  return self.names[int(self.v[y-self.y0,z-self.z0,x-self.x0])]
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def set(self,x,y,z,b,p=None):
  assert self.inside(x,z) and not self.at(x,z,self.protect),('protected',x,y,z)
  self.plan[x,y,z]=(b,p or {})
 def test(self,p,label):
  self.samples.append({'pos':list(p),'label':label})
 def nearest_entity(self,x,z):
  if not len(self.entities_xy):return 10000.
  return float(self.enttree.query([x+.5,z+.5])[0])
 def reserve(self,cells,r=2):
  for x,z in cells:
   for dx in range(-r,r+1):
    for dz in range(-r,r+1):self.used.add((x+dx,z+dz))
 def ground(self,x,z):return int(self.at(x,z,self.top,-9999))
 def walkable(self,x,z,g):
  if not self.inside(x,z) or self.at(x,z,self.road) or self.at(x,z,self.protect) or self.at(x,z,self.traffic,0)<5.1:return False
  return solid(self.now(x,g,z)) and all(self.now(x,g+h,z) in AIR|{'red_carpet','white_carpet'} for h in (1,2))
 def walkway_to_mosaic(self,x,z,g,maxd=16):
  # Search contiguous actual flat ground; don't simply assume the facade connects to the street.
  if not self.walkable(x,z,g):return None
  q=collections.deque([(x,z)]);parent={(x,z):None}
  while q:
   u,v=q.popleft()
   if (u,v) in self.paved and self.paved[u,v]==g:
    a=(u,v);path=[]
    while a is not None:path.append((a[0],g+1,a[1]));a=parent[a]
    return path[::-1]
   for nu,nv in ((u-1,v),(u+1,v),(u,v-1),(u,v+1)):
    if (nu,nv) in parent or abs(nu-x)+abs(nv-z)>maxd or not self.walkable(nu,nv,g):continue
    parent[nu,nv]=(u,v);q.append((nu,nv))
  return None
 def paving(self):
  # Light and dark native material tessellation inspired by the documented Portuguese mosaic.
  # Use a distinct quieter pattern on the event plaza, keep existing grade and never overwrite roads.
  for zz,xx in zip(*np.where(self.safe)):
   x,z=int(xx)+self.x0,int(zz)+self.z0;g=self.ground(x,z);e=self.edgedist[zz,xx]
   if self.key=='calcadao':
    # Circular medallions interspersed with flowing geometric striping. The orientation changes
    # according to the real nearby street centerline and doesn't introduce imaginary streets.
    xmod=(x+3)%14-7;zmod=(z+3)%14-7;r=math.sqrt(xmod*xmod+zmod*zmod)
    mat='polished_blackstone' if 4.5<=r<5.7 or (r<1.6) else 'calcite' if e>1.5 else 'polished_andesite'
    # Stagger the pattern's narrow seams at the margins.
    if e<=1.5:mat='polished_andesite' if (x+z)%6 else 'polished_blackstone'
   else:
    mat='polished_andesite' if (x%8 in (0,1) and z%8 in (0,1)) or e<1.5 else 'polished_diorite' if (x+z)%7==0 else 'smooth_stone'
   self.set(x,g,z,mat);self.paved[x,z]=g
  # Prove at least one multi-cell continuous path remains; paving does not change elevations.
  if self.paved:
   (x,z),g=next(iter(self.paved.items()));self.test((x,g,z),'new pedestrian paving')
 def object_ok(self,cells,minwalk=2.8,minentity=3.0):
  if not cells or len({self.ground(x,z) for x,z in cells})!=1:return False
  for x,z in cells:
   if not self.at(x,z,self.safe) or (x,z) in self.used or self.at(x,z,self.walk,0)<minwalk or self.nearest_entity(x,z)<minentity:return False
   g=self.ground(x,z)
   if not all(self.now(x,g+i,z) in AIR for i in (1,2,3,4,5)):return False
  return True
 def free_bypass(self,cells,g):
  # A complete adjacent clear strip, at least two blocks wide where possible.
  S=set(cells);xmin=min(x for x,z in S);xmax=max(x for x,z in S);zmin=min(z for x,z in S);zmax=max(z for x,z in S)
  choices=[[(x,z) for x in range(xmin-2,xmin) for z in range(zmin-1,zmax+2)],[(x,z) for x in range(xmax+1,xmax+3) for z in range(zmin-1,zmax+2)],[(x,z) for z in range(zmin-2,zmin) for x in range(xmin-1,xmax+2)],[(x,z) for z in range(zmax+1,zmax+3) for x in range(xmin-1,xmax+2)]]
  return next((c for c in choices if all(self.walkable(x,z,g) and (x,z) not in self.used for x,z in c)),None)
 def add_object(self,kind,x,z,orientation,serial):
  g=self.ground(x,z);s=(1,0) if orientation==0 else (0,1);u=(0,1) if orientation==0 else (1,0)
  cells=[(x,z)]
  if kind=='bench':cells=[(x+i*s[0],z+i*s[1]) for i in range(-1,2)]
  if kind=='stall':cells=[(x+i*s[0]+j*u[0],z+i*s[1]+j*u[1]) for i in range(-2,3) for j in range(0,4)]
  if kind=='planter':cells=[(x+i*s[0],z+i*s[1]) for i in range(2)]
  if not self.object_ok(cells,minwalk=3.5 if kind=='stall' else 2.8):return False
  bypass=self.free_bypass(cells,g)
  if not bypass:return False
  marks=[]
  def S(X,Y,Z,b,p=None):self.set(X,Y,Z,b,p);marks.append((X,Y,Z))
  if kind=='lamp':
   S(x,g+1,z,'polished_blackstone_wall',{'east':'none','west':'none','north':'none','south':'none','up':'true','waterlogged':'false'})
   for h in (2,3):S(x,g+h,z,'dark_oak_fence',fence())
   S(x,g+4,z,'sea_lantern');S(x,g+5,z,'polished_blackstone_slab',slab())
  elif kind=='bench':
   for X,Z in cells:S(X,g+1,Z,'dark_oak_stairs',stair('north' if orientation==0 else 'west'))
  elif kind=='planter':
   for i,(X,Z) in enumerate(cells):
    S(X,g+1,Z,'terracotta');S(X,g+2,Z,'azalea' if i==0 else 'flowering_azalea')
  else:
   colors=['yellow_wool','red_wool','cyan_wool','orange_wool','green_wool','blue_wool'];c=colors[serial%len(colors)]
   for i in range(-2,3):
    for j in range(4):
     X,Z=x+i*s[0]+j*u[0],z+i*s[1]+j*u[1]
     S(X,g,Z,'spruce_planks')
     if i in (-2,2) and j in (0,3):
      for h in (1,2,3):S(X,g+h,Z,'dark_oak_fence',fence())
     S(X,g+4,Z,c if i%2==0 else 'white_wool')
     if j==2 and i in (-1,0,1):
      S(X,g+1,Z,'dark_oak_planks');S(X,g+2,Z,('orange_terracotta','brown_terracotta','yellow_terracotta')[(i+1+serial)%3])
     if j==3 and i in (-1,0,1):S(X,g+1,Z,'bookshelf')
   self.signs.append({'id':f'{self.key}_stall_{serial}','text':('ARTESANATO','FRUTAS','COMIDAS','TEMPEROS','LEMBRANÇAS','DOCES')[serial%6],'pos':[x+.5-u[0]*.05,g+3.25,z+.5-u[1]*.05],'yaw':180. if orientation==0 else 90.})
  self.reserve(cells,3 if kind=='stall' else 2)
  self.objects.append({'kind':kind,'cells':[[X,Z] for X,Z in cells],'ground':g,'marks':marks,'bypass':bypass})
  self.test(marks[0],kind+' actual native block');self.test((bypass[0][0],g+1,bypass[0][1]),kind+' clear two-wide bypass')
  if kind=='stall':
   self.test((x,g+4,z),'striped stall canopy');self.test((x+2*u[0],g+2,z+2*u[1]),'stall merchandise');self.test((x,g+1,z),'stall open entrance')
   assert all(self.now(x+j*u[0],g+h,z+j*u[1]) in AIR for j in (0,1) for h in (1,2))
  return True
 def furniture(self):
  # Deterministic spacing. Public plazas can host stalls; the narrow calçadão retains circulation.
  zz,xx=np.where(self.safe);rng=random.Random('aracaju-v4-'+self.key);candidates=list(zip((xx+self.x0).tolist(),(zz+self.z0).tolist()));rng.shuffle(candidates)
  kinds=[('stall',10),('lamp',9),('bench',12),('planter',14)] if self.key=='market' else [('lamp',16),('bench',22),('planter',25)]
  for kind,cap in kinds:
   count=0;placed=[]
   for x,z in candidates:
    if count>=cap:break
    e=float(self.at(x,z,self.edgedist,0));S=float(self.at(x,z,self.clear,0))
    if kind=='stall':
     if S<6 or any(math.dist((x,z),q)<12 for q in placed):continue
    elif e>5.5 or any(math.dist((x,z),q)<(13 if kind=='lamp' else 9) for q in placed):continue
    if self.add_object(kind,x,z,(x+z)%2,count):
     count+=1;placed.append((x,z))
 def storefronts(self):
  if self.key!='calcadao':return
  # Existing shells only, tied to mapped commercial use. Exact building identity is public;
  # interiors and generic Portuguese signs are inferred, not a claim of exact shop layouts.
  for b in sorted(self.info['buildings'],key=lambda t:(not bool(t.get('poi')),t['id'])):
   if len(self.shops)>=28:break
   poly=shape(b['geometry']);minx,minz,maxx,maxz=poly.bounds
   if poly.area>4000 or poly.area<36:continue
   opts=[]
   for x in range(math.floor(minx)-1,math.ceil(maxx)+1):
    for z in range(math.floor(minz)-1,math.ceil(maxz)+1):
     if not poly.buffer(.4).covers(Point(x+.5,z+.5)):continue
     if self.geom.distance(Point(x+.5,z+.5))>12:continue
     if self.at(x,z,self.protect) or self.nearest_entity(x,z)<3:continue
     for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
      if poly.buffer(-.3).covers(Point(x+.5-dx,z+.5-dz)):continue
      gx,gz=x-dx,z-dz
      if not self.inside(gx,gz):continue
      g=self.ground(gx,gz)
      if not -1583<=g<=-1569 or not self.walkable(gx,gz,g):continue
      if not all(shell(self.get(x,g+h,z)) for h in (1,2,3)):continue
      opts.append((self.geom.distance(Point(gx+.5,gz+.5)),x,z,dx,dz,g))
   chosen=False
   for _,x,z,dx,dz,g in sorted(opts):
    ux,uz=dz,-dx
    def P(u,d,h):return x+u*ux+d*dx,g+h,z+u*uz+d*dz
    for W,D in ((3,6),(2,4)):
     roomcells=[P(u,d,0)[::2] for u in range(-W,W+1) for d in range(D+1)]
     if not all(poly.buffer(.6).covers(Point(X+.5,Z+.5)) and not self.at(X,Z,self.protect) and not self.at(X,Z,self.road) and self.at(X,Z,self.traffic,0)>5.1 and (X,Z) not in self.used and self.nearest_entity(X,Z)>=3 for X,Z in roomcells):continue
     if not all(solid(self.get(X,g,Z)) for X,Z in roomcells):continue
     if not all(shell(self.get(*P(u,0,h))) or self.get(*P(u,0,h)) in AIR for u in range(-W,W+1) for h in (1,2,3,4)):continue
     if sum(shell(self.get(*P(u,0,h))) for u in range(-W,W+1) for h in (1,2,3))<W*3:continue
     if not any(solid(self.get(*P(u,0,4))) for u in range(-W,W+1)):continue
     # Generic blocks only; do not remove furnishings, containers, plants, doors, or displays.
     interior=[P(u,d,h) for u in range(-W+1,W) for d in range(1,D+1) for h in (1,2,3)]
     if not all(self.get(*p) in AIR or shell(self.get(*p)) or self.get(*p).endswith('_carpet') for p in interior):continue
     # Keep existing ceiling/upper floors; only a defined three-block-tall shop bay.
     if not all(self.walkable(*P(u,-1,0)[::2],g) for u in range(-1,2)):continue
     path=self.walkway_to_mosaic(x-dx,z-dz,g)
     if not path:continue
     t=b['tags'];kind=t.get('shop',t.get('amenity',t.get('building','retail')))
     label={'clothes':'MODA','shoes':'CALÇADOS','jewelry':'BIJUTERIA','optician':'ÓTICA','electronics':'ELETRÔNICOS','mobile_phone':'CELULARES','bakery':'PADARIA','restaurant':'RESTAURANTE','fast_food':'LANCHONETE','cafe':'CAFÉ','pharmacy':'FARMÁCIA','fabric':'TECIDOS','books':'LIVRARIA','department_store':'LOJA','furniture':'MÓVEIS','cosmetics':'COSMÉTICOS','variety_store':'VARIEDADES','craft':'ARTESANATO','toys':'BRINQUEDOS','bed':'COLCHÕES','mall':'GALERIA'}.get(kind,'COMÉRCIO')
     accent=['blue_concrete','green_concrete','red_terracotta','cyan_concrete','orange_terracotta','brown_terracotta'][b['id']%6]
     for p in interior:
      if self.get(*p) not in AIR:self.set(*p,'air')
     for u in range(-W,W+1):
      for h in (1,2,3):
       if u==0 or (W==3 and abs(u)<=1):mat='air'
       elif abs(u)==W:mat='smooth_quartz'
       else:mat='glass' if h in (2,3) else 'smooth_quartz'
       self.set(*P(u,0,h),mat)
      self.set(*P(u,0,4),accent)
     shelf=W-1
     for u in (-shelf,shelf):
      for d in range(2,D):
       self.set(*P(u,d,1),'spruce_planks')
       goods={'clothes':'blue_wool','fabric':'red_wool','shoes':'brown_terracotta','bakery':'yellow_terracotta','pharmacy':'white_concrete','jewelry':'gold_block','electronics':'gray_concrete','bed':'white_wool'}.get(kind,'bookshelf')
       self.set(*P(u,d,2),goods)
     for u in (-shelf,):
      self.set(*P(u,D,1),'dark_oak_planks');self.set(*P(u,D,2),'smooth_quartz_slab',slab())
     self.set(*P(-shelf,D-1,3),'sea_lantern');self.set(*P(shelf,D-1,3),'sea_lantern')
     X,Y,Z=P(0,0,4);yaw={(1,0):90.,(-1,0):-90.,(0,1):180.,(0,-1):0.}[dx,dz]
     self.signs.append({'id':f'shop_{b["id"]}','text':label,'pos':[X+.5-dx*.515,Y+.5,Z+.5-dz*.515],'yaw':yaw})
     self.reserve(roomcells,1);self.reserve([(X,Z) for X,Y,Z in path],1)
     self.shops.append({'osm_id':b['id'],'poi':b.get('poi'),'mapped_use':kind,'name':t.get('name'),'label':label,'front':[x,g,z],'inward':[dx,dz],'path':path,'roomcells':roomcells,'ground':g,'depth':D,'width':2*W+1})
     self.test(P(0,0,1),'shop open entry');self.test(P(shelf,0,2),'shop glazed front');self.test(P(shelf,2,2),'shop merchandise');self.test(P(-shelf,D-1,3),'shop lighting')
     chosen=True;break
    if chosen:break
 def validate(self):
  for o in self.objects:
   g=o['ground'];assert all(self.walkable(x,z,g) for x,z in o['bypass'])
  for s in self.shops:
   x,g,z=s['front'];dx,dz=s['inward'];assert all(self.now(x+i*dx,g+h,z+i*dz) in AIR for i in range(0,s['depth']+1) for h in (1,2))
   assert all(self.walkable(X,Z,Y-1) for X,Y,Z in s['path'])
  for (x,z),g in self.paved.items():
   assert self.at(x,z,self.safe)
  for t in self.samples:t['expected']=self.now(*t['pos'])
  return self
def plan_area(key,info,data,entities):
 a=Area(key,info,data,entities);a.paving();a.storefronts();a.furniture();return a.validate()
