"""Conservative native residential architecture and functional furnishing.
The inferred plans are original designs inside matched public map footprints, not private surveyed plans."""
import numpy as np,math,collections,hashlib
from scipy.ndimage import label,binary_erosion,binary_dilation,distance_transform_edt
AIR={'air','cave_air','void_air','light'}
FLOOR={'smooth_stone','stone','stone_bricks','cracked_stone_bricks','polished_andesite','polished_diorite','polished_granite','cobblestone','andesite','diorite','granite','white_concrete','gray_concrete','light_gray_concrete','white_terracotta','terracotta','light_gray_terracotta','gray_terracotta','yellow_terracotta','red_terracotta','smooth_quartz','quartz_block','oak_planks','spruce_planks','birch_planks','dark_oak_planks','jungle_planks','sandstone','smooth_sandstone','bricks','cyan_terracotta','pink_terracotta','red_concrete','yellow_concrete','blue_concrete','calcite','grass_block','dirt','coarse_dirt','sand','orange_terracotta','green_terracotta','lime_terracotta','brown_terracotta','light_blue_terracotta','blue_terracotta','pink_concrete','light_blue_concrete','orange_concrete','brown_concrete','green_concrete'}
NEUTRAL={'white_concrete','light_gray_concrete','gray_concrete','white_terracotta','light_gray_terracotta','gray_terracotta','smooth_sandstone','sandstone','calcite','polished_andesite','polished_diorite'}
MASONRY=NEUTRAL|{'stone_bricks','bricks','terracotta','orange_terracotta','red_terracotta','cyan_terracotta','yellow_terracotta'}
DIRS=((1,0),(-1,0),(0,1),(0,-1));FACING={(1,0):'east',(-1,0):'west',(0,1):'south',(0,-1):'north'}
LABELS={'grageru':'Grageru','atalaia':'Atalaia','farolandia':'Farolândia'}
PALETTES=[('smooth_sandstone','white_concrete','polished_andesite'),('white_concrete','smooth_sandstone','polished_andesite'),('white_terracotta','white_concrete','brown_terracotta'),('light_gray_concrete','white_concrete','polished_andesite'),('light_blue_terracotta','white_concrete','gray_terracotta'),('white_concrete','light_gray_terracotta','gray_concrete'),('smooth_sandstone','terracotta','brown_terracotta')]
COLORS={'white':'white_concrete','cream':'smooth_sandstone','beige':'smooth_sandstone','grey':'light_gray_concrete','gray':'light_gray_concrete','yellow':'yellow_terracotta','red':'red_terracotta','orange':'orange_terracotta','blue':'light_blue_concrete','green':'green_terracotta','pink':'white_terracotta','brown':'brown_terracotta'}
def props_stair(f):return {'facing':f,'half':'bottom','shape':'straight','waterlogged':'false'}
def fence():return dict(north='false',south='false',east='false',west='false',waterlogged='false')
def slab():return dict(type='bottom',waterlogged='false')
def lantern():return dict(hanging='false',waterlogged='false')
class Tile:
 def __init__(self,k,r,d,entities):
  self.key=k;self.info=r;self.v=d['v'];self.names=list(d['names']);self.y0,self.z0,self.x0=r['origin'];self.z1=self.z0+self.v.shape[1];self.x1=self.x0+self.v.shape[2];self.entities=entities
  for s in ('owner','road','public','lock','traffic','walk'):setattr(self,s,d[s])
  self.plan={};self.houses=[];self.samples=[];self.beds={};self.rejections=collections.Counter()
  self.top=np.max(np.where(self.v>0,np.arange(self.v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0)+self.y0
 def get(self,x,y,z):
  if not (self.x0<=x<self.x1 and self.z0<=z<self.z1 and self.y0<=y<self.y0+self.v.shape[0]):return 'missing'
  return str(self.names[int(self.v[y-self.y0,z-self.z0,x-self.x0])])
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def build(self,world=None):
  self.world=world
  for r in self.info['records']:
   h=House(self,r)
   if not h.matched():self.rejections[h.reason]+=1;continue
   h.facade();h.furnish()
   if not h.plan:self.rejections['matched_no_safe_edits']+=1;continue
   # extract normalizes light to air: preserve invisible light blocks, whole
   # correlated house plan rejected if any addition would overwrite one.
   if world is not None and any(world.get(*p)=='light' for p in h.plan):
    self.rejections['existing_invisible_light_protection']+=1;continue
   assert not set(self.plan)&set(h.plan)
   self.plan.update(h.plan);self.beds.update(h.beds);self.samples+=h.samples
   self.houses.append(h.summary())
  return self
class House:
 def __init__(self,t,r):
  self.t=t;self.r=r;self.id=r['key'];self.osm=r['osm_way_id'];self.key=t.key
  X,Z=np.where(t.owner==self.id)[1],np.where(t.owner==self.id)[0]
  a=max(0,int(X.min())-6);b=min(t.owner.shape[1],int(X.max())+7);c=max(0,int(Z.min())-6);d=min(t.owner.shape[0],int(Z.max())+7)
  self.x0=t.x0+a;self.z0=t.z0+c;self.x1=t.x0+b;self.z1=t.z0+d;self.y0=t.y0;self.v=t.v[:,c:d,a:b];self.names=t.names
  self.owner=t.owner[c:d,a:b];self.m=self.owner==self.id;self.top=t.top[c:d,a:b]
  self.allowed=self.m&~t.road[c:d,a:b]&~t.public[c:d,a:b]&~t.lock[c:d,a:b]&(t.traffic[c:d,a:b]>5.2)
  self.edge=self.m&~binary_erosion(self.m,iterations=2)
  self.X,self.Z=np.meshgrid(np.arange(self.x0,self.x1)+.5,np.arange(self.z0,self.z1)+.5)
  self.entities=[e for e in t.entities if self.x0-8<=e['pos'][0]<=self.x1+8 and self.z0-8<=e['pos'][2]<=self.z1+8]
  self.floor_native=np.isin(self.names,list(FLOOR));self.air_native=np.isin(self.names,list(AIR));self.pass_native=np.array([b in AIR or b.endswith(('_door','_carpet')) or b=='ladder' for b in self.names])
  self.plan={};self.beds={};self.samples=[];self.groups=[];self.facades=[];self.door=None;self.floor_reports=[];self.reason='unmatched'
 def idx(self,x,z):return z-self.z0,x-self.x0
 def at(self,x,z,m):return self.x0<=x<self.x1 and self.z0<=z<self.z1 and bool(m[self.idx(x,z)])
 def get(self,x,y,z):return self.t.get(x,y,z)
 def now(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.get(x,y,z)
 def coords(self,m):return [(int(x)+self.x0,int(z)+self.z0) for z,x in zip(*np.where(m))]
 def put(self,x,y,z,b,p=None):
  assert self.at(x,z,self.allowed) and (x,y,z) not in self.plan,(self.osm,x,y,z,b)
  self.plan[(x,y,z)]=(b,p or {})
 def test(self,p,label):
  self.samples.append({'site':self.key,'building':self.osm,'pos':list(map(int,p)),'expected':self.now(*p),'label':label})
 def walkmap(self,y):
  i=y-self.y0
  return self.floor_native[self.v[i]]&self.pass_native[self.v[i+1]]&self.pass_native[self.v[i+2]]
 def matched(self):
  if self.allowed.sum()<20:self.reason='too_little_safe_footprint';return False
  near=binary_dilation(self.m,iterations=3)&~self.m&(self.owner==0)
  hs=self.top[near];hs=hs[(hs>-1593)&(hs<-1545)]
  if len(hs)<10:self.reason='no_exterior_ground';return False
  g0=collections.Counter(map(int,hs)).most_common(1)[0][0]
  roof=int(np.median(self.top[self.m]));self.roof=roof
  if not 3<=roof-g0<=24:self.reason='roof_ground_height_unmatched';return False
  self.ground_hint=g0;self.floors=[]
  vals=[]
  for y in range(max(self.y0+2,g0-3),min(roof-2,g0+4)+1):
   w=self.walkmap(y)&self.m&(self.top>=y+3)
   if w.sum()>=max(7,.13*self.m.sum()):vals.append((abs(y-g0),-int(w.sum()),y))
  if not vals:self.reason='no_match_to_native_occupied_floor';return False
  self.g=min(vals)[2]
  for y in range(self.g,min(self.roof-2,self.g+18)+1):
   w=self.walkmap(y)&self.m&(self.top>=y+3)
   if w.sum()>=max(7,.20*self.m.sum()) and (not self.floors or y-self.floors[-1]>=3):self.floors.append(y)
  if self.g not in self.floors:self.floors.insert(0,self.g)
  # reject height/footprint mismatch if too few mapped cells have overhead cover
  if np.mean(self.top[self.m]>=self.g+3)<.75:self.reason='insufficient_native_roof_coverage';return False
  return True
 def protection(self,y):
  m=np.zeros(self.m.shape,bool)
  for e in self.entities:
   x,Y,z=e['pos'];tr=e['transformation'];tags=e['tags'];typ=e['id']
   if typ=='minecraft:item_display' and any(a.startswith(('interior32_','public36_','neighborhood34_','street33_','landscape35_')) for a in tags):r=3.0;lo,hi=Y-1,Y+3
   elif typ=='minecraft:text_display':r=4.;lo,hi=Y-2,Y+3
   elif typ.endswith('_display'):
    r=max(3.5,math.sqrt(sum(float(t)**2 for t in tr.get('scale',[])))+math.sqrt(sum(float(t)**2 for t in tr.get('translation',[])))+3);lo,hi=Y-r,Y+r
   else:r=2.5;lo,hi=Y-2,Y+3
   if y+2>=lo and y+1<=hi:m|=(self.X-x)**2+(self.Z-z)**2<=r*r
  return m
 def facade(self):
  main,trim,base=PALETTES[self.osm%len(PALETTES)];tag=self.r['tags'].get('building:colour','').lower()
  if tag in COLORS:main=COLORS[tag]
  elif tag and tag not in COLORS:return # unknown explicit color: preserve
  # Only full-cube neutral masonry on actual exposed perimeter; preserve glass,
  # existing roof shapes, door/window openings, and non-neutral source materials.
  for x,z in self.coords(self.edge&self.allowed):
   for y in range(self.g+1,min(self.roof,self.g+19)+1):
    b=self.get(x,y,z)
    if b not in NEUTRAL:continue
    if not any(self.get(x+dx,y,z+dz) in AIR and not self.at(x+dx,z+dz,self.m) for dx,dz in DIRS):continue
    # Retain exact roof geometry, distinct small base and slab/cornice bands.
    n=base if y==self.g+1 else trim if y==self.roof or y in self.floors[1:] else main
    if b!=n:self.put(x,y,z,n);self.facades.append((x,y,z))
  if self.facades:
   p=self.facades[len(self.facades)//2];self.test(p,'exposed facade material')
 def access(self,y,w):
  ll,_=label(w);outside=w&(self.owner==0)&(self.top<=y+2)
  exterior=set(map(int,ll[outside]))-{0}
  inside=set(map(int,ll[w&self.m&(self.top>=y+3)]))-{0}
  if exterior&inside:return w,exterior
  # No existing ground access at this floor. A single native door in the
  # existing opaque wall, only between same-grade exterior and interior.
  p=self.protection(y)
  cand=[]
  for x,z in self.coords(self.edge&self.allowed&~p):
   if self.get(x,y,z) not in FLOOR or self.get(x,y+3,z) in AIR:continue
   if self.get(x,y+1,z) not in MASONRY or self.get(x,y+2,z) not in MASONRY:continue
   if (x,y+1,z) in self.plan or (x,y+2,z) in self.plan:
    # facade swaps may be safely superseded; update sample list later
    pass
   for dx,dz in DIRS:
    ax,az=x+dx,z+dz;ix,iz=x-dx,z-dz
    if not self.at(ax,az,outside&~p) or not self.at(ix,iz,w&self.m):continue
    if int(ll[self.idx(ix,iz)]) not in inside or int(ll[self.idx(ax,az)]) not in exterior:continue
    if self.get(x,y,z) in ('grass_block','dirt','sand'):continue
    cand.append((int(ll[self.idx(ix,iz)]),x,z,dx,dz))
  if not cand:return w,exterior
  sizes=np.bincount(ll.ravel());_,x,z,dx,dz=max(cand,key=lambda q:(sizes[q[0]],-((q[1]*7+q[2]*11)%31)))
  for h,half in ((1,'lower'),(2,'upper')):
   pos=(x,y+h,z)
   if pos in self.plan:self.plan.pop(pos);self.facades.remove(pos);self.samples=[s for s in self.samples if tuple(s['pos'])!=pos]
   self.put(x,y+h,z,'birch_door',{'facing':FACING[dx,dz],'half':half,'hinge':'left','open':'false','powered':'false'})
   self.test(pos,'new native exterior door '+half)
  self.door=(x,z);w=w.copy();w[self.idx(x,z)]=True
  ll,_=label(w);exterior=set(map(int,ll[outside]))-{0}
  return w,exterior
 def furnish(self):
  for y in self.floors:
   i=y-self.y0;w=self.walkmap(y);p=self.protection(y)
   if y==self.g:
    w,valid=self.access(y,w);ll,_=label(w)
   else:
    # Only furnish upper floors with actual ladder/door connection. No claim
    # that inferred guest/private rooms correspond to real rooms.
    ll,_=label(w);stairs=np.isin(self.v[i-1:i+4], [j for j,b in enumerate(self.names) if b=='ladder']).any(axis=0)
    access=w&binary_dilation(stairs,iterations=1);valid=set(map(int,ll[access]))-{0}
   if not valid:continue
   # Avoid all existing access blocks (ladder, door, trapdoor) and preserve
   # a two-block approach. Native stairs not assumed to be a stairway.
   stairs=np.isin(self.v[i-1:i+4],[j for j,b in enumerate(self.names) if b=='ladder' or b.endswith(('_door','_trapdoor'))]).any(axis=0)
   if self.door and y==self.g:stairs[self.idx(*self.door)]=True
   free=self.allowed&w&(self.top>=y+3)&self.air_native[self.v[i+1]]&self.air_native[self.v[i+2]]&~p&~binary_dilation(stairs,iterations=2)&np.isin(ll,list(valid))
   if self.t.world is not None:
    # Audit deliberately normalizes invisible light to air. Resolve exact block
    # states before choosing fixtures, preserving lights without dropping the house.
    for X,Z in self.coords(free):
     if any(self.t.world.get(X,y+h,Z)=='light' for h in (1,2)):free[self.idx(X,Z)]=False
   reserve=free.copy();active=w.copy();n_before=len(self.groups);dist=distance_transform_edt(w&self.m)
   target=min(5,max(1,int(free.sum()//16)))
   # Varied room functions, with a working vanilla bed, seating, kitchen and desk.
   types=['bedroom','living','kitchen','dining','desk'] if y==self.g else ['bedroom','desk','living','dining','kitchen']
   if free.sum()<16:types=['bedroom','living','desk','kitchen','dining']
   for j in range(target):
    kind=types[j%len(types)]
    # Most useful along a wall, but leave all original components connected.
    loc=sorted(self.coords(reserve),key=lambda q:(abs(dist[self.idx(*q)]-2.0),((q[0]*73+q[1]*31+self.osm)%131)))
    success=False
    for x,z in loc:
     for dx,dz in DIRS:
      tx,tz=-dz,dx
      cells=[(x,z),(x+dx,z+dz),(x+tx,z+tz)]
      bypass=[(x+2*tx,z+2*tz),(x+dx+tx,z+dz+tz)]
      if not all(self.at(a,b,reserve) for a,b in cells):continue
      if not all(self.at(a,b,active&self.m) for a,b in bypass):continue
      cid=int(ll[self.idx(x,z)])
      if cid not in valid or not all(int(ll[self.idx(a,b)])==cid for a,b in cells+bypass):continue
      nxt=active.copy()
      for a,b in cells:nxt[self.idx(a,b)]=False
      nl,_=label(nxt);ids=np.unique(nl[(ll==cid)&nxt]);ids=ids[ids>0]
      if len(ids)!=1:continue
      # Keep at least one continuously open approach, do not place a
      # furnishing into already planned facade or access blocks.
      if any((a,y+h,b) in self.plan for a,b in cells for h in (1,2)):continue
      a,b=cells[1];c,d=cells[2];wood=('birch','spruce','oak','dark_oak')[self.osm%4]
      if kind=='bedroom':
       cc=('white','light_gray','cyan','blue','red','green')[self.osm%6];bed=cc+'_bed'
       for X,Z,part in ((x,z,'foot'),(a,b,'head')):
        self.put(X,y+1,Z,bed,{'facing':FACING[dx,dz],'part':part,'occupied':'false'})
        self.beds[X,y+1,Z]=part
       self.put(c,y+1,d,wood+'_planks');self.put(c,y+2,d,'lantern',lantern())
      elif kind=='kitchen':
       self.put(x,y+1,z,'smooth_quartz');self.put(a,y+1,b,'cauldron');self.put(c,y+1,d,'polished_andesite')
      elif kind=='living':
       f=FACING[tx,tz];self.put(x,y+1,z,wood+'_stairs',props_stair(f));self.put(a,y+1,b,wood+'_stairs',props_stair(f));self.put(c,y+1,d,wood+'_fence',fence());self.put(c,y+2,d,wood+'_slab',slab())
      elif kind=='dining':
       self.put(x,y+1,z,wood+'_fence',fence());self.put(x,y+2,z,wood+'_slab',slab());self.put(a,y+1,b,wood+'_stairs',props_stair(FACING[-dx,-dz]));self.put(c,y+1,d,wood+'_stairs',props_stair(FACING[-tx,-tz]))
      else:
       self.put(x,y+1,z,wood+'_planks');self.put(x,y+2,z,'lantern',lantern());self.put(a,y+1,b,'bookshelf');self.put(c,y+1,d,wood+'_stairs',props_stair(FACING[-tx,-tz]))
      active=nxt;blk=np.zeros(self.m.shape,bool)
      for A,B in cells+bypass:blk[self.idx(A,B)]=True
      reserve&=~binary_dilation(blk,iterations=1)
      self.groups.append({'kind':kind,'floor':y,'cells':cells,'bypass':bypass})
      for A,B in cells:self.test((A,y+1,B),kind)
      A,B=bypass[0];self.test((A,y+1,B),'clear floor approach')
      success=True;break
     if success:break
    if not success:continue
   nl,_=label(active)
   for cid in np.unique(ll[w]):
    ids=np.unique(nl[(ll==cid)&active]);assert len(ids[ids>0])==1
   assert np.all(active[w&stairs])
   self.floor_reports.append({'floor':y,'groups':len(self.groups)-n_before,'safe_cells':int(free.sum()),'walkable_before':int((w&self.m).sum()),'walkable_after':int((active&self.m).sum()),'original_components_preserved':True})
 def summary(self):
  return {'osm_way_id':self.osm,'evidence':self.r['evidence'],'center':self.r['center'],'bounds':self.r['bounds'],'floor':self.g,'roof':self.roof,'native_floors':self.floors,'facade_blocks':len(self.facades),'groups':self.groups,'floor_reports':self.floor_reports,'new_native_door':list(self.door) if self.door else None,'changed_blocks':len(self.plan)}
def plan_area(k,r,d,entities,world=None):return Tile(k,r,d,entities).build(world)
if __name__=='__main__':
 import sys,json
 from pathlib import Path
 p=Path(sys.argv[1]);m=json.loads((p/'audit.json').read_text())
 for k,r in m.items():
  t=plan_area(k,r,np.load(p/(k+'.npz')),json.loads((p/(k+'_entities.json')).read_text()))
  print(k,'houses',len(t.houses),'facade',sum(h['facade_blocks'] for h in t.houses),'groups',collections.Counter(g['kind'] for h in t.houses for g in h['groups']),'doors',sum(bool(h['new_native_door']) for h in t.houses),'blocks',len(t.plan),'rejected',dict(t.rejections),'tests',len(t.samples))
