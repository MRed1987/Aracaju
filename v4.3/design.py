"""Install original native visitor furnishings only in actual empty public venue rooms."""
import math,collections
import numpy as np
from scipy.ndimage import label,distance_transform_edt
AIR={'air','cave_air','void_air','light'}
FLOOR={'smooth_stone','stone','stone_bricks','cracked_stone_bricks','polished_andesite','polished_diorite','polished_granite','cobblestone','andesite','diorite','granite','white_concrete','gray_concrete','light_gray_concrete','white_terracotta','terracotta','light_gray_terracotta','gray_terracotta','yellow_terracotta','red_terracotta','smooth_quartz','quartz_block','oak_planks','spruce_planks','birch_planks','dark_oak_planks','jungle_planks','sandstone','smooth_sandstone','bricks','cyan_terracotta','pink_terracotta','red_concrete','yellow_concrete','blue_concrete','calcite','grass_block','dirt','coarse_dirt','sand'}
WALL={'white_concrete','light_gray_concrete','gray_concrete','pink_terracotta','white_terracotta','light_gray_terracotta','gray_terracotta','terracotta','smooth_sandstone','sandstone','stone_bricks','smooth_quartz'}
COLORS=['cyan','yellow','red','orange','blue','green','magenta']
def slab():return {'type':'bottom','waterlogged':'false'}
def fence():return {'north':'false','south':'false','east':'false','west':'false','waterlogged':'false'}
def stair(f):return {'facing':f,'half':'bottom','shape':'straight','waterlogged':'false'}
def lantern():return {'hanging':'false','waterlogged':'false'}
class Area:
 def __init__(self,k,r,d,e):
  self.key=k;self.info=r;self.v=d['v'];self.names=list(d['names']);self.y0,self.z0,self.x0=r['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.entities=e
  for s in ('mask','core','protect','traffic','walk'):setattr(self,s,d[s])
  self.plan={};self.objects=[];self.signs=[];self.samples=[];self.metadata={};self.facade=[];self.portal=[];self.mosaic=[]
  self.allowed=self.mask&~self.protect&(self.traffic>5.2)
  names=np.asarray(self.names);solid=np.isin(names,list(FLOOR));self.free={}
  for g in range(-1584,-1567):
   j=g-self.y0
   floor=solid[self.v[j]];clear=(self.v[j+1]==0)&(self.v[j+2]==0)
   covered=(self.v[j+3:j+16]>0).any(axis=0)
   # Passarela is an open-air market: allow the existing bare paved public floor as well.
   if k=='passarela':covered|=floor
   inside=self.mask&floor&clear&covered
   if inside.sum()>=12:self.free[g]=inside
  self.levels=sorted(g for g in self.free if self.free[g].sum()>=max(v.sum() for v in self.free.values())*.40)
  self.g=self.levels[0] if self.levels else -1579
  self.metadata['candidate_floors']={g:int(v.sum()) for g,v in self.free.items()}
  self.original=self.free.get(self.g,np.zeros(self.mask.shape,bool));self.active=self.original.copy()
  self.base_labels,self.base_num=label(self.original)
  self.safe=self.core&self.allowed&self.original
  self.edge=distance_transform_edt(self.mask)
  self.clear=distance_transform_edt(self.original)
  # Exclude narrow gaps, doors and all existing models. No replacements for furnishings.
  self.reserve=np.zeros(self.mask.shape,bool)
 def idx(self,x,z):return z-self.z0,x-self.x0
 def inside(self,x,z):return self.x0<=x<self.x1 and self.z0<=z<self.z1
 def at(self,x,z,ar):return bool(ar[self.idx(x,z)]) if self.inside(x,z) else False
 def get(self,x,y,z):
  if not (self.inside(x,z) and self.y0<=y<self.y0+self.v.shape[0]):return 'missing'
  return str(self.names[int(self.v[y-self.y0,z-self.z0,x-self.x0])])
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def ground(self,x,z):return self.g
 def test(self,p,label):self.samples.append({'pos':list(map(int,p)),'label':label})
 def place(self,x,y,z,b,p=None):
  assert self.at(x,z,self.allowed) and self.get(x,y,z) in AIR and (x,y,z) not in self.plan,(self.key,x,y,z,b,self.get(x,y,z))
  self.plan[x,y,z]=(b,p or {})
 def connectivity(self,obstacles):
  # Every connected pre-build walking component must remain one connected
  # component after furniture. Additionally retain a two-cell-wide bypass.
  test=self.active.copy()
  for x,z in obstacles:test[self.idx(x,z)]=False
  lab,num=label(test)
  for n in np.unique(self.base_labels[self.active]):
   if n==0:continue
   ids=np.unique(lab[(self.base_labels==n)&test]);ids=ids[ids>0]
   if len(ids)!=1:return None
  return test
 def slots(self,kind,w,d,height,num):
  if not self.levels:return
  g=self.g
  # Checkerboard distribution, with guaranteed clear front access for every stall.
  cand=[]
  for zz,xx in zip(*np.where(self.safe)):
   x,z=int(xx)+self.x0,int(zz)+self.z0
   if (x-self.x0)%(2 if kind=='mini_stall' else 3) or (z-self.z0)%(2 if kind=='mini_stall' else 3):continue
   for rot in (0,1,2,3):
    score=float(self.clear[zz,xx])+float(self.edge[zz,xx])*.04
    # Prefer the room edges so its middle remains a circulatory corridor.
    cand.append((abs(score-5.0)+((x*13+z*7+rot)%17)*.01,x,z,rot))
  made=0
  for _,x,z,rot in sorted(cand):
   def P(i,j):
    dx,dz=((1,0),(0,1),(-1,0),(0,-1))[rot];ux,uz=-dz,dx
    return x+i*dx+j*ux,z+i*dz+j*uz
   cells=[P(i,j) for i in range(w) for j in range(d)]
   margin=[P(i,j) for i in range(-1,w+1) for j in range(-2,d+1) if not (0<=i<w and 0<=j<d)]
   bypass=[P(i,j) for i in range(w) for j in (-2,-1)]
   if any(not self.at(X,Z,self.safe) or self.at(X,Z,self.reserve) for X,Z in cells):continue
   if any(not self.at(X,Z,self.active) for X,Z in margin):continue
   if any(not all(self.now(X,g+h,Z) in AIR for h in range(1,height+1)) for X,Z in cells):continue
   # Additional two-wide front access check means no stall can face another wall.
   new=self.connectivity(cells)
   if new is None:continue
   self.active=new
   for X,Z in cells+margin:
    if self.inside(X,Z):self.reserve[self.idx(X,Z)]=True
   i=len(self.objects);accent=COLORS[i%len(COLORS)];labeltxt=''
   def B(u,h,v,b,p=None):
    X,Z=P(u,v);self.place(X,g+h,Z,b,p)
   if kind in ('craft_stall','food_stall'):
    # Rear timber shelving, varied goods on the front counter, coloured textile canopy.
    goods=[('terracotta','orange_terracotta','flower_pot','brown_wool','yellow_terracotta'),('white_wool','cyan_wool','red_wool','yellow_wool','pink_wool'),('hay_block','stripped_oak_wood','bamboo_block','brown_terracotta','white_wool'),('blue_terracotta','white_terracotta','cyan_terracotta','orange_terracotta','yellow_terracotta')]
    names=['Cerâmica','Rendas e bordados','Palha e madeira','Lembranças']
    if kind=='food_stall':items=['brown_wool','hay_block','melon','pumpkin','brown_terracotta'];labeltxt=['Sabores de Sergipe','Café e lanches','Castanha de caju'][i%3]
    else:items=goods[i%4];labeltxt=names[i%4]
    for u in range(w):
     B(u,1,0,'spruce_planks')
     if u<w-1:B(u,2,0,items[u%len(items)])
     B(u,1,d-1,'dark_oak_planks')
     B(u,2,d-1,'bookshelf' if kind=='craft_stall' else 'smooth_sandstone')
    # Native canopy at +4, independent of the existing roof.
    if height>=4:
     for u in range(w):
      for v in range(d):B(u,4,v,(accent if u%2==0 else 'white')+'_wool')
     for u in (0,w-1):
      for v in (0,d-1):
       B(u,3,v,'dark_oak_fence',fence())
    else:
     B(w-1,2,0,'lantern',lantern())
     B(0,3,d-1,accent+'_wool')
   elif kind=='mini_stall':
    for u in range(w):
     B(u,1,0,'spruce_planks');B(u,2,0,['orange_terracotta','cyan_wool','white_wool','brown_terracotta'][(i+u)%4])
     B(u,1,1,'dark_oak_planks');B(u,2,1,'bookshelf');B(u,3,1,accent+'_wool')
    labeltxt=['Rendas','Cerâmica','Lembranças','Artesanato'][i%4]
   elif kind=='gallery':
    # Small independent sculpture plinths, lighting and a textile artwork.
    for u in range(w):
     B(u,1,0,'smooth_quartz')
     B(u,2,0,['cut_sandstone','orange_terracotta','chiseled_sandstone','cyan_terracotta'][u%4])
     if u%2==0:B(u,3,0,'lantern',lantern())
    for u in range(w):B(u,1,d-1,'spruce_planks')
    labeltxt=['Arte sergipana','Cerâmica regional','Arte em madeira','Arte têxtil'][i%4]
   elif kind=='table_group':
    B(1,1,1,'dark_oak_fence',fence());B(1,2,1,'spruce_slab',{'type':'top','waterlogged':'false'});B(1,3,1,'lantern',lantern())
    for u,v,face in ((0,1,('east','south','west','north')[rot]),(2,1,('west','north','east','south')[rot]),(1,0,('south','west','north','east')[rot]),(1,2,('north','east','south','west')[rot])):B(u,1,v,'oak_stairs',stair(face))
   elif kind=='bench':
    for u in range(w):B(u,1,0,'dark_oak_stairs',stair(('north','east','south','west')[rot]))
    B(0,1,1,'smooth_sandstone');B(0,2,1,'lantern',lantern())
   # Labels sit within the stall's dedicated reserved area, above the counter.
   if labeltxt:
    X,Z=P(w//2,0);self.signs.append({'id':self.key+'_'+str(i),'text':labeltxt,'pos':[X+.5,g+3.1,Z+.5],'yaw':[180.,270.,0.,90.][rot],'scale':.69})
   first=next(p for p in self.plan if p[1]==g+1 and p[::2] in cells)
   self.test(first,kind+' furniture');self.test((*bypass[0][:1],g+1,bypass[0][1]),kind+' clear aisle')
   if height>=4:self.test((*P(0,0)[:1],g+4,P(0,0)[1]),kind+' overhead')
   self.objects.append({'kind':kind,'cells':cells,'ground':g,'bypass':bypass,'name':labeltxt})
   made+=1
   if made>=num:break
 def facade_color(self):
  if self.key!='cultura':return
  # Reference photos show yellow masonry. Restrict changes to existing generic
  # solid native exterior wall blocks, never glass, doorway, roof or old fixtures.
  g=self.g;edge=self.mask&~self.core&self.allowed
  by=collections.Counter()
  for zz,xx in zip(*np.where(edge)):
   x,z=int(xx)+self.x0,int(zz)+self.z0
   for h in (1,2,3):
    if self.get(x,g+h,z) in WALL|{'mushroom_stem'}:by[self.get(x,g+h,z)]+=1
  # Exact observed white mushroom-stem native wall masonry is generic Arnis
  # construction, rather than a historical material model. Preserve the gray
  # base and every glazed opening; color only the existing paired upper wall.
  for zz,xx in zip(*np.where(edge)):
   x,z=int(xx)+self.x0,int(zz)+self.z0
   if not all(self.get(x,g+h,z)=='mushroom_stem' for h in (3,4)):continue
   for h in (3,4):
    p=(x,g+h,z);self.plan[p]=('yellow_terracotta',{});self.facade.append(p)
  for p in self.facade[::max(1,len(self.facade)//8)]:self.test(p,'yellow exterior masonry')
 def entrance(self):
  if self.key!='feira':return
  # The actual ground-floor market was not connected to the main exterior
  # walking component. Add a 2-wide portal THROUGH existing native masonry
  # only, inside the OSM polygon, leaving the original header/roof intact.
  g=self.g;assert g==-1579
  for x in (7085,7086):
   for h in (1,2,3):
    p=x,g+h,-4305
    assert self.at(x,-4305,self.allowed) and self.get(*p) in {'stone_bricks','pink_terracotta','light_gray_stained_glass'}
    self.plan[p]=('air',{});self.portal.append(p);self.test(p,'new open market entry')
   for z in range(-4309,-4301):
    assert self.get(x,g,z) in FLOOR
    assert all(self.now(x,g+h,z) in AIR for h in (1,2))
  self.signs.append({'id':'feira_main_entry','text':'FEIRA DO TURISTA','pos':[7086.,g+3.65,-4304.97],'yaw':180.,'scale':1.05})
  # Reference entrance features a black-and-white wave floor. Interpret this
  # within an actual unobstructed paved interior span, not across the road.
  for x in range(7079,7093):
   for z in range(-4304,-4298):
    if not self.at(x,z,self.allowed) or not self.at(x,z,self.original):continue
    if self.get(x,g,z)!='white_concrete':continue
    if any(self.now(x,g+h,z) not in AIR for h in (1,2)):continue
    if any(self.at(x+i,z+j,self.reserve) for i in (-1,0,1) for j in (-1,0,1)):continue
    p=x,g,z;black=((z+4304)-round(1.35*math.sin((x-7079)*math.pi/5)))%5 in (0,1)
    if black:self.plan[p]=('black_concrete',{});self.mosaic.append(p)
  for p in self.mosaic[::max(1,len(self.mosaic)//6)]:self.test(p,'entrance wave mosaic')
 def exterior_access(self):
  # Connect the actual ground-floor furniture to an exterior component,
  # including pre-existing accessible doors and carpets, on the full crop.
  g=self.g;j=g-self.y0
  floors=np.isin(self.names,list(FLOOR|{'gray_concrete_powder'}));passage=np.array([b in AIR or b.endswith('_door') or b.endswith('_carpet') for b in self.names])
  area=floors[self.v[j]]&passage[self.v[j+1]]&passage[self.v[j+2]]
  for (x,y,z),(b,p) in self.plan.items():
   if y in (g+1,g+2):
    area[self.idx(x,z)]=self.now(x,g+1,z) in AIR and self.now(x,g+2,z) in AIR and self.now(x,g,z) in FLOOR
  lab,num=label(area);out=np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]);out=out[out>0]
  assert len(out)>0
  for o in self.objects:
   assert any(lab[self.idx(x,z)] in out for x,z in o['bypass']),('no exterior access',self.key,o)
  self.metadata['furniture_groups_with_exterior_path']=len(self.objects)
  self.metadata['new_entry_voxels']=len(self.portal);self.metadata['wave_floor_voxels']=len(self.mosaic)
 def verify(self):
  for o in self.objects:
   for x,z in o['bypass']:
    assert self.now(x,self.g+1,z) in AIR and self.now(x,self.g+2,z) in AIR
  for (x,y,z),(b,p) in self.plan.items():
   assert self.at(x,z,self.allowed)
   if (x,y,z) not in self.facade+self.portal+self.mosaic:assert self.get(x,y,z) in AIR
  # Independently recheck connectivity against final blocks, not placement records.
  now=self.original.copy()
  for x,y,z in self.plan:
   if y in (self.g+1,self.g+2) and self.plan[x,y,z][0] not in AIR:now[self.idx(x,z)]=False
  lab,_=label(now)
  for n in np.unique(self.base_labels):
   if n==0:continue
   ids=np.unique(lab[(self.base_labels==n)&now]);assert len(ids[ids>0])==1
  self.exterior_access()
  self.metadata.update({'original_walkable_cells':int(self.original.sum()),'remaining_walkable_cells':int(now.sum()),'walkable_components_before':int(self.base_num),'furniture_groups':len(self.objects),'recolored_exterior_wall_blocks':len(self.facade),'ground':self.g})
def plan_area(k,r,d,e):
 a=Area(k,r,d,e)
 if k=='feira':
  a.slots('craft_stall',4,3,4,12);a.slots('food_stall',4,3,3,6);a.slots('table_group',3,3,3,10);a.entrance()
 elif k=='cultura':
  a.slots('gallery',3,2,3,12);a.slots('bench',3,2,2,5);a.facade_color()
 else:
  a.slots('craft_stall',4,3,3,20);a.slots('mini_stall',2,2,3,16);a.slots('bench',3,2,2,8)
 # A named orientation label at the first public exhibition/craft module.
 if k!='feira' and a.signs:
  a.signs[0]['text']=('CENTRO DE CULTURA E ARTE J. INÁCIO' if k=='cultura' else 'PASSARELA DO ARTESANATO')+' · '+a.signs[0]['text']
  a.signs[0]['scale']=.57
 a.verify();return a
