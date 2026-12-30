"""Hotel corridor: occupancy-preserving facade repairs and floor-specific native fixtures."""
import math,collections,importlib.util
from pathlib import Path
import numpy as np
from scipy.ndimage import label,binary_erosion,binary_dilation,distance_transform_edt
P=Path(__file__).resolve().parent
p=P.parent/('v4.4' if (P.parent/'v4.4').exists() else 'v44')/'design.py'
spec=importlib.util.spec_from_file_location('d44',p);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
AIR=old.AIR
FLOOR=old.FLOOR|{'blue_terracotta','orange_terracotta','smooth_sandstone','cut_sandstone'}
LABELS={'celi':'Celi Hotel Aracaju','ibis':'ibis budget Aracaju','praiaemar':'Hotel Praia e Mar','viamar':'Via Mar Praia Hotel','rainha':'A Rainha da Peixada','coco':'Former mapped Coco Sergipe venue'}
FLOORS={'celi':[-1578,-1573,-1570,-1567],'ibis':[-1580,-1574,-1570,-1566,-1562,-1558,-1554,-1550],'praiaemar':[-1579,-1574,-1571,-1568],'viamar':[-1579,-1574,-1571],'rainha':[-1579,-1574],'coco':[-1579,-1574]}
ROOFS={'celi':-1563,'ibis':-1545,'praiaemar':-1564,'viamar':-1567,'rainha':-1570,'coco':-1570}
DIRS=((1,0),(-1,0),(0,1),(0,-1))
class Area(old.Site):
 def __init__(self,k,r,d,e):
  self.key=k;self.info=r;self.v=d['v'];self.names=list(d['names']);self.y0,self.z0,self.x0=r['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.entities=e
  for key in ('mask','core','protect','traffic','walk','fringe','other'):setattr(self,key,d[key])
  self.plan={};self.objects=[];self.signs=[];self.samples=[];self.metadata={};self.facade=[];self.retire=[]
  self.floors=FLOORS[k];self.g=self.floors[0];self.roof=ROOFS[k];self.shell=self.mask.copy()
  self.allowed=self.mask&(self.traffic>5.2)&(~self.other if k!='viamar' else True)
  self.facade_shell=self.mask.copy()
  if k in ('celi','ibis','praiaemar'):
   lab,_=label(self.v[self.roof-self.y0]>0);cid=collections.Counter(lab[self.mask]).most_common(1)[0][0]
   assert cid>0;area=lab==cid;assert (area&~self.fringe).sum()==0 and (area&self.mask).sum()>=self.mask.sum()*.98
   self.facade_shell=area;self.allowed|=area&self.fringe&~self.other&(self.traffic>5.2)
  self.edge=self.facade_shell&~binary_erosion(self.facade_shell,iterations=2)
  self.inner=self.mask&~self.edge
  self.X,self.Z=np.meshgrid(np.arange(self.x0,self.x1)+.5,np.arange(self.z0,self.z1)+.5)
  self.metadata={'mapped_cells':int(self.mask.sum()),'native_floors':self.floors,'roof':self.roof,'overlap_cells':int((self.mask&self.other).sum()),'mode':'material only within named overlapping footprint' if k=='viamar' else 'conservative native fixtures and material changes' }
 def protection(self,y):
  q=np.zeros_like(self.mask)
  for e in self.entities:
   x,Y,z=e['pos'];tags=e['tags'];tr=e['transformation']
   # Compensated resource-pack model scales: known item furniture geometry fits
   # the conservative 3.5m horizontal, -1..+3m vertical exclusion envelope.
   if e['id']=='minecraft:item_display' and any(t.startswith(('interior32_','public36_')) for t in tags):
    radius=3.5;lo,hi=Y-1,Y+3
   elif e['id']=='minecraft:text_display':
    radius=5.;lo,hi=Y-2,Y+3
   elif e['id'].endswith('_display'):
    radius=max(4.,math.sqrt(sum(float(t)**2 for t in tr.get('scale',[])))+math.sqrt(sum(float(t)**2 for t in tr.get('translation',[])))+4)
    lo,hi=Y-radius,Y+radius
   else:
    radius=3.;lo,hi=Y-2,Y+3
   if y+2>=lo and y+1<=hi:q|=(self.X-x)**2+(self.Z-z)**2<=radius**2
  return q
 def facade_repair(self):
  k=self.key
  if k not in ('celi','ibis','praiaemar','viamar'):return
  # Only original wall and slab material cubes; retain all windows and floor footprints.
  for x,z in self.coords(self.edge&self.allowed):
   for y in range(self.g+1,self.roof+1):
    b=self.get(x,y,z);n=None
    # Recolor facade walls, never unseen interior furniture or voids.
    exposed=any(self.get(x+dx,y,z+dz) in AIR and not self.at(x+dx,z+dz,self.facade_shell) for dx,dz in DIRS)
    if not exposed:continue
    if k=='celi':
     if b in ('gray_concrete','light_gray_concrete','polished_andesite') and y not in self.floors+[self.roof]:n='smooth_sandstone'
     if b=='cyan_terracotta':n='white_concrete'
     if y in self.floors[1:]+[self.roof] and b in ('polished_andesite','gray_concrete','gray_terracotta','light_gray_concrete'):n='white_concrete'
    elif k=='ibis':
     if b in ('gray_concrete','white_concrete'):n='smooth_sandstone'
     if y in self.floors[1:]+[self.roof-1] and b in ('gray_concrete','white_concrete','polished_andesite','polished_diorite'):n='blue_terracotta'
     if y==self.roof and b in ('light_gray_concrete','polished_diorite','polished_andesite'):n='blue_terracotta'
    elif k=='praiaemar':
     if b=='orange_terracotta':
      # Distinct navy piers alternating with cream masonry, unchanged glazing.
      n='blue_terracotta' if (x//5)%3==0 else 'smooth_sandstone'
      if y>=self.roof-1:n='white_concrete'
     if b in ('gray_concrete','gray_terracotta','stone_bricks','polished_diorite'):
      n='white_concrete' if y in self.floors[1:]+[self.roof] else 'smooth_sandstone'
    elif k=='viamar':
     if b in ('white_concrete','calcite','gray_concrete','stone_bricks'):
      n='red_terracotta' if y in self.floors[1:]+[self.roof] else 'smooth_sandstone'
    if n and n!=b:
     self.set(x,y,z,n);self.facade.append((x,y,z))
  for b in sorted({self.plan[p][0] for p in self.facade}):
   pts=[p for p in self.facade if self.plan[p][0]==b];self.test(pts[len(pts)//2],'reference-informed facade '+b)
  self.metadata['facade_material_swaps']=len(self.facade)
 def original_walk(self,y):
  i=y-self.y0
  solid=np.isin(self.names,list(FLOOR))
  passable=np.array([b in AIR or b.endswith(('_door','_carpet')) or b=='ladder' for b in self.names])
  return solid[self.v[i]]&passable[self.v[i+1]]&passable[self.v[i+2]]
 def coco_access(self):
  if self.key!='coco':return
  x,z=6313,-2987;y=self.g
  assert self.at(x,z,self.allowed) and not self.at(x,z,self.protection(y))
  assert self.get(x,y,z) in FLOOR and self.get(x,y+1,z)=='stone_bricks' and self.get(x,y+2,z)=='gray_stained_glass'
  ll,_=label(self.original_walk(y));ids={int(ll[self.idx(x+dx,z+dz)]) for dx,dz in DIRS};assert {1,5}<=ids
  for h in (1,2):self.set(x,y+h,z,'air');self.test((x,y+h,z),'new public access opening')
  self.metadata['new_access_opening']=[x,y+1,z]
 def furniture(self):
  if self.key=='viamar':return
  # Rainha/Coco do not have a verified stair/ladder connection to upper floor;
  # furnish their ground floors only. No fictional private room plans.
  for y in self.floors if self.key in ('celi','ibis','praiaemar') else [self.g]:
   i=y-self.y0
   orig=self.original_walk(y)
   if self.key=='coco' and y==self.g:
    x,_,z=self.metadata['new_access_opening'];orig[self.idx(x,z)]=True
   ll,n=label(orig)
   occ=orig.copy();valid=np.isin(self.names,list(AIR));free=self.inner&self.allowed&orig&valid[self.v[i+1]]&valid[self.v[i+2]]&~self.protection(y)
   stair=np.zeros_like(free)
   for h in range(-1,4):
    stair|=np.isin(self.v[i+h], [j for j,b in enumerate(self.names) if b=='ladder' or b.endswith(('_door','_trapdoor'))])
   if self.key=='coco':
    a,_,b=self.metadata['new_access_opening'];stair[self.idx(a,b)]=True
   free&=~binary_dilation(stair,iterations=2)
   # On ground level require existing exterior connection (component touches outside footprint).
   if y==self.g:
    ids=np.unique(ll[orig&~self.mask]);free&=np.isin(ll,ids[ids>0])
   # Exclude tiny isolated components and preserve generous approach at each group.
   counts=np.bincount(ll.ravel());free&=counts[ll]>=24
   reserve=free.copy();before_count=len(self.objects)
   target=min(12,max(3,int(free.sum()//28)))
   for j in range(target):
    candidates=self.coords(reserve)
    # Choose compact three-block group in open floor, spaced apart.
    candidates.sort(key=lambda p:((p[0]*73+p[1]*31+y*11)%137,p[0],p[1]))
    placed=False
    for x,z in candidates:
     for dx,dz in DIRS:
      # Two blocks along wall/desk and a chair in front; one open approach
      # immediately adjacent to chair. This fits at 1m raster resolution.
      tx,tz=-dz,dx
      cells=[(x,z),(x+dx,z+dz),(x+tx,z+tz)]
      bypass=[(x+2*tx,z+2*tz),(x+dx+tx,z+dz+tz)]
      if not all(self.at(a,b,reserve) for a,b in cells):continue
      if not all(self.at(a,b,occ) and self.at(a,b,self.mask) for a,b in bypass):continue
      cid=ll[self.idx(x,z)]
      if not cid or not all(ll[self.idx(a,b)]==cid for a,b in cells+bypass):continue
      test=occ.copy()
      for a,b in cells:test[self.idx(a,b)]=False
      nl,_=label(test);ids=np.unique(nl[(ll==cid)&test]);ids=ids[ids>0]
      if len(ids)!=1:continue
      # Existing original standing-cell components remain connected, except occupied furniture cells.
      dining=self.key in ('rainha','coco') or (y==self.g and j%2==0)
      stairface={(1,0):'east',(-1,0):'west',(0,1):'south',(0,-1):'north'}
      facing=stairface[-tx,-tz]
      props={'facing':facing,'half':'bottom','shape':'straight','waterlogged':'false'}
      if dining:
       wood='dark_oak' if self.key=='rainha' else 'spruce'
       self.set(x,y+1,z,wood+'_fence',old.old.fence())
       self.set(x,y+2,z,wood+'_slab',old.old.slab())
       a,b=cells[1];self.set(a,y+1,b,wood+'_stairs',props)
       a,b=cells[2];self.set(a,y+1,b,wood+'_stairs',props)
       kind='native_dining_group'
      else:
       wood='birch' if self.key=='ibis' else 'spruce'
       self.set(x,y+1,z,wood+'_planks')
       self.set(x,y+2,z,'lantern',old.old.lantern())
       a,b=cells[1];self.set(a,y+1,b,'bookshelf')
       a,b=cells[2];self.set(a,y+1,b,wood+'_stairs',props)
       kind='native_guest_desk_group' if y!=self.g else 'native_lobby_group'
      occ=test
      block=np.zeros_like(free)
      for a,b in cells+bypass:block[self.idx(a,b)]=True
      reserve&=~binary_dilation(block,iterations=2)
      o={'kind':kind,'floor':y,'cells':cells,'bypass':bypass};self.objects.append(o)
      for a,b in cells:self.test((a,y+1,b),kind)
      a,b=bypass[0];self.test((a,y+1,b),'preserved approach')
      placed=True;break
     if placed:break
    if not placed:break
   # Validate every retained original walking component, all doors and ladder columns.
   nl,_=label(occ)
   for cid in np.unique(ll[orig]):
    ids=np.unique(nl[(ll==cid)&occ]);assert len(ids[ids>0])==1
   assert np.all(occ[orig&stair])
   self.metadata.setdefault('floor_reports',[]).append({'floor':y,'original_walk_cells':int((orig&self.mask).sum()),'remaining_walk_cells':int((occ&self.mask).sum()),'safe_cells':int(free.sum()),'groups':len(self.objects)-before_count,'original_components_preserved':True})
 def balcony_accents(self):
  if self.key!='praiaemar':return
  # Only decorative 1m external balcony sill/rail segments, against an existing
  # window and floor, no usable balcony or added interior space. Avoid every
  # unrelated mapped building and both vehicle and walking paths.
  q=self.fringe&~self.other&(self.traffic>5.2)&(self.walk>2.0)
  counts=[]
  for y in self.floors[1:]:
   protected=self.protection(y);placed=[]
   for x,z in sorted(self.coords(self.edge&self.allowed),key=lambda p:self.traffic[self.idx(*p)]):
    if self.get(x,y+1,z) not in ('gray_stained_glass','light_gray_stained_glass'):continue
    if self.get(x,y,z) not in FLOOR:continue
    for dx,dz in DIRS:
     a,b=x+dx,z+dz
     if not self.at(a,b,q&~self.mask&~protected):continue
     if not all(self.now(a,y+h,b) in AIR for h in (0,1,2)):continue
     if any((a-c)**2+(b-d)**2<4 for c,d in placed):continue
     self.allowed[self.idx(a,b)]=True
     self.set(a,y,b,'quartz_block');self.set(a,y+1,b,'white_stained_glass')
     self.test((a,y,b),'white window sill accent');self.test((a,y+1,b),'white glass balcony accent')
     placed.append((a,b));break
    if len(placed)>=8:break
   counts.append(len(placed))
  self.metadata['white_balcony_sill_accents']=sum(counts)
def plan_area(k,r,d,e):
 a=Area(k,r,d,e);a.facade_repair();a.coco_access();a.furniture();a.balcony_accents()
 assert a.plan,k
 return a
if __name__=='__main__':
 import json,sys
 p=Path(sys.argv[1]);m=json.loads((p/'audit.json').read_text())
 for k,r in m.items():
  a=plan_area(k,r,np.load(p/(k+'.npz')),json.loads((p/(k+'_entities.json')).read_text()))
  print(k,len(a.plan),len(a.objects),a.metadata)
