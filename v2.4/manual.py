"""Public-reference inspired landmark furniture, generic fictional tower interiors.
All furniture placements are constrained to already open indoor spaces.
No private floor plans are used."""
from nbt import *
from scipy.ndimage import label,distance_transform_edt
from scipy.spatial.transform import Rotation
import uuid,json,random
W=World('package/saves/Aracaju Ultimate')
counts=collections.Counter(); arrivals={}; uuids=[]
def disp(p,s,b,group,yaw=0):
 p=np.asarray(p,float);s=np.asarray(s,float);R=Rotation.from_euler('y',yaw,degrees=True).as_matrix();t=-R@(s/2);q=Rotation.from_matrix(R).as_quat()
 ident=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v24/'+group+'/'+str(len(uuids)));uuids.append(ident.bytes)
 e={'id':T(8,'minecraft:block_display'),'UUID':T(11,ident.bytes),'Pos':T(9,(6,p.tolist())),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v24',group])),'Invulnerable':T(1,1),'NoGravity':T(1,1),'block_state':T(10,state(b)),'transformation':T(10,{'translation':T(9,(5,t.tolist())),'scale':T(9,(5,s.tolist())),'left_rotation':T(9,(5,q.tolist())),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'billboard':T(8,'fixed'),'view_range':T(5,.7),'width':T(5,2.),'height':T(5,2.),'shadow_radius':T(5,0.)}
 W.add_entity(p[0],p[2],e);counts[group]+=1
def box(x,y,z,s,b,g,yaw=0):disp((x,y,z),s,b,g,yaw)
def surface(x,y,z):return W.get(x,y-1,z)
def walk(x,y,z):return W.get(x,y,z) in AIR and W.get(x,y+1,z) in AIR and surface(x,y,z) not in AIR|{'water'}
def roommask(X,Z,r,y):
 mask=np.zeros((r*2,r*2),bool)
 for ix,x in enumerate(range(X-r,X+r)):
  for iz,z in enumerate(range(Z-r,Z+r)):
   f=surface(x,y,z);b=W.get(x,y,z);b2=W.get(x,y+1,z);h,roof=W.top(x,z)
   mask[iz,ix]=f not in AIR|{'water','grass_block','dirt','stone','sand'} and b in AIR and b2 in AIR and h>=y+2 and not any(k in roof for k in ['leaves','log','grass','water'])
 lab,n=label(mask)
 return {i:{(int(x+X-r),int(z+Z-r)) for z,x in np.argwhere(lab==i)} for i in range(1,n+1)}
def light(x,y,z):
 if W.get(x,y,z) in AIR:W.set(x,y,z,'light',{'level':'13','waterlogged':'false'})
def area(room,x,z,r=1):return all((x+dx,z+dz) in room for dx in range(-r,r+1) for dz in range(-r,r+1))
def valid_anchor(room,y,occupied,r=1):
 return [(x,z) for x,z in sorted(room) if area(room,x,z,r) and all((x+dx,z+dz) not in occupied for dx in range(-r,r+1) for dz in range(-r,r+1)) and all(walk(x+dx,y,z+dz) for dx in range(-r,r+1) for dz in range(-r,r+1))]
def reserve(occ,x,z,r=1):occ.update((x+dx,z+dz) for dx in range(-r,r+1) for dz in range(-r,r+1))
def arrival(name,room,y,occupied):
 c=[(x,z) for x,z in room if (x,z) not in occupied and walk(x,y,z)]
 if not c:return
 x,z=max(c,key=lambda p:sum((p[0]+dx,p[1]+dz) in room and (p[0]+dx,p[1]+dz) not in occupied for dx in range(-2,3) for dz in range(-2,3)))
 arrivals[name]=[x+.5,y,z+.5]
def chair(x,y,z,angle,g,wood='dark_oak_planks',cushion='white_wool'):
 R=Rotation.from_euler('y',angle,degrees=True).as_matrix()
 def d(u,h,v,sz,b):
  p=np.array([x,y,z])+R@np.array([u,h,v]);disp(p,sz,b,g,angle)
 for a in [-.22,.22]:
  for b in [-.22,.22]:d(a,.21,b,(.087,.42,.087),wood)
 d(0,.45,0,(.58,.12,.58),wood);d(0,.52,0,(.50,.055,.49),cushion)
 for a in [-.23,.23]:d(a,.73,.265,(.075,.65,.075),wood)
 for h in [.78,.90,1.02]:d(0,h,.266,(.53,.08,.08),wood)
def table(x,y,z,g,wood='dark_oak_planks',linen='white_wool'):
 # Solid wooden leg and tabletop. Place settings: ceramic plates, drinking glasses and cutlery.
 for a in [-.43,.43]:
  for b in [-.43,.43]:box(x+a,y+.36,z+b,(.10,.72,.10),wood,g)
 box(x,y+.76,z,(1.27,.13,1.27),wood,g);box(x,y+.837,z,(1.05,.026,1.05),linen,g)
 for dx,dz in [(-.39,0),(.39,0),(0,-.39),(0,.39)]:
  box(x+dx,y+.862,z+dz,(.35,.025,.35),'smooth_quartz',g)
  box(x+dx*.83,y+.883,z+dz*.83,(.24,.018,.24),'quartz_block',g)
  box(x+dx-dz*.43,y+.875,z+dz+dx*.43,(.033,.026,.23),'iron_block',g,90 if dx else 0)
  box(x+dx*.58-dz*.50,y+.925,z+dz*.58+dx*.50,(.11,.16,.11),'white_stained_glass',g)
 box(x,y+.94,z,(.15,.20,.15),'terracotta',g)
 box(x,y+1.10,z,(.20,.18,.20),'azalea_leaves',g)
 for angle,dx,dz in [(90,-.99,0),(-90,.99,0),(180,0,-.99),(0,0,.99)]:chair(x+dx,y,z+dz,angle,g,wood,'white_wool')
def lounge(x,y,z,g):
 box(x,y+.25,z,(2.50,.42,.82),'dark_oak_planks',g)
 for a in [-.82,0,.82]:box(x+a,y+.53,z,(.77,.16,.70),'white_wool',g);box(x+a,y+.83,z+.37,(.77,.45,.16),'white_wool',g)
 for a in [-1.22,1.22]:box(x+a,y+.59,z,(.18,.44,.81),'dark_oak_planks',g)
 box(x,y+.44,z-1.11,(1.25,.12,.65),'dark_oak_planks',g)
 for a in [-.48,.48]:
  for b in [-1.32,-.90]:box(x+a,y+.20,z+b,(.08,.40,.08),'dark_oak_planks',g)
 box(x,y+.52,z-1.11,(.29,.04,.24),'smooth_quartz',g)
def bed(x,y,z,g):
 # A modelled hotel double bed with wood frame, linen, two pillows, desk/nightstand.
 box(x,y+.20,z,(1.77,.37,2.13),'dark_oak_planks',g)
 for a in [-.79,.79]:
  for b in [-.95,.95]:box(x+a,y+.07,z+b,(.13,.14,.13),'dark_oak_planks',g)
 box(x,y+.45,z,(1.71,.20,2.05),'white_wool',g)
 box(x,y+.575,z-.35,(1.76,.08,1.36),'white_wool',g)
 box(x,y+.63,z-.97,(1.76,.08,.24),'cyan_wool',g)
 for a in [-.43,.43]:box(x+a,y+.64,z+.66,(.69,.15,.45),'white_wool',g)
 box(x,y+.67,z+1.05,(1.88,.84,.12),'dark_oak_planks',g)
 for a in [-1.16,1.16]:
  box(x+a,y+.28,z+.69,(.44,.52,.52),'dark_oak_planks',g)
  box(x+a,y+.58,z+.69,(.40,.07,.45),'smooth_sandstone',g)
  box(x+a,y+.76,z+.69,(.09,.29,.09),'dark_oak_planks',g)
  box(x+a,y+.95,z+.69,(.34,.24,.34),'white_wool',g)
def planter(x,y,z,g):
 box(x,y+.22,z,(.47,.43,.47),'terracotta',g)
 box(x,y+.46,z,(.39,.06,.39),'brown_terracotta',g)
 box(x,y+.69,z,(.085,.47,.085),'jungle_log',g)
 for dx,dz in [(0,0),(.19,.12),(-.19,.12),(0,-.23)]:box(x+dx,y+.94,z+dz,(.33,.38,.31),'azalea_leaves',g)
# Aruanã: preserve previous pool, palms and terrace. Furnish compatible public
# pavilion (Sollo-inspired wood/tables) and three small guestroom-like spaces.
hotel=roommask(2865,1665,35,-1577);g='aruana_sollo_inspired'
room=hotel[2];y=-1577;occ=set()
# determininistic placements with separation and a clear aisle
for x,z in [(2861,1653),(2866,1652),(2869,1656),(2864,1657)]:
 if area(room,x,z,1) and all((x+dx,z+dz) not in occ for dx in range(-1,2) for dz in range(-1,2)):
  table(x+.5,y,z+.5,g,'spruce_planks','white_wool');reserve(occ,x,z,1);light(x,y+2,z);counts['hotel_tables']+=1
# additional two table group where enough room
for x,z in valid_anchor(room,y,occ):
 if counts['hotel_tables']>=5:break
 if any(abs(x-xx)+abs(z-zz)<2 for xx,zz in occ):continue
 table(x+.5,y,z+.5,g,'spruce_planks','white_wool');reserve(occ,x,z,1);light(x,y+2,z);counts['hotel_tables']+=1
# warm pendant fittings and greenery along existing edges
for x,z in sorted(room):
 if (x,z) in occ:continue
 if (x+z)%8==0 and sum((x+dx,z+dz) in room for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])<=2:
  planter(x+.5,y,z+.5,g);occ.add((x,z));counts['hotel_planters']+=1
 if counts['hotel_planters']>=4:break
arrival('aruana_sollo',room,y,occ)
for k in [11,13,18]:
 room=hotel.get(k,set());g='aruana_guestroom_inspired';occ=set()
 anchors=valid_anchor(room,y,occ)
 if not anchors:continue
 x,z=max(anchors,key=lambda p:sum((p[0]+dx,p[1]+dz) in room for dx in range(-2,3) for dz in range(-2,3)))
 bed(x+.5,y,z+.5,g);reserve(occ,x,z,1);light(x,y+2,z);counts['hotel_guestrooms']+=1
 # Desk or luggage bench where room outline permits.
 for xx,zz in sorted(room):
  if (xx,zz) not in occ and sum((xx+dx,zz+dz) in room for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])>=2 and walk(xx,y,zz):
   box(xx+.5,y+.36,zz+.5,(.80,.70,.54),'dark_oak_planks',g);box(xx+.5,y+.75,zz+.5,(.85,.08,.58),'smooth_sandstone',g)
   box(xx+.5,y+.99,zz+.58,(.50,.39,.065),'black_concrete',g);occ.add((xx,zz));break
 arrival('aruana_guestroom_'+str(k),room,y,occ)
# Pitú: retain all earlier detail entities; find unused cells inside dining room.
pitu=roommask(6481,-3365,22,-1578);y=-1578;g='pitu_additional_interior';room=pitu[7]|pitu[11]
occ=set()
for cx in range(6460//16,6504//16+1):
 for cz in range(-3387//16,-3343//16+1):
  raw=read_region_chunk(W.region(cx,cz,'entities'),cx,cz)
  if raw:
   for e in listv(Reader(raw).root()[1],'Entities'):
    p=listv(e,'Pos')
    if len(p)==3 and y-.1<=p[1]<=y+1.5:reserve(occ,math.floor(p[0]),math.floor(p[2]),0)
# Existing tables remain. Only add new settings in fully clear 3x3 patches.
for x,z in valid_anchor(room,y,occ):
 if counts['pitu_tables']>=4:break
 if not area(room,x,z,1) or any((x+dx,z+dz) in occ for dx in range(-1,2) for dz in range(-1,2)):continue
 table(x+.5,y,z+.5,g,'dark_oak_planks','light_gray_wool');reserve(occ,x,z,1);light(x,y+2,z);counts['pitu_tables']+=1
# Wall-side miniature display shelf with clay bowls and bottles, leaving openings untouched.
for x,z in sorted(room):
 if (x,z) in occ or not walk(x,y,z):continue
 for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)]:
  if W.get(x+dx,y,z+dz) not in ('bricks','brown_terracotta','dark_oak_planks') or W.get(x+dx,y+1,z+dz) not in ('bricks','brown_terracotta','dark_oak_planks'):continue
  # shelves against masonry, narrow enough to preserve aisle.
  angle=90 if dx else 0;px=x+.5+dx*.34;pz=z+.5+dz*.34
  box(px,y+1.22,pz,(.72,.10,.26),'dark_oak_planks',g,angle);box(px,y+1.58,pz,(.72,.10,.26),'dark_oak_planks',g,angle)
  for yy in [1.32,1.68]:
   for step,b in [(-.23,'terracotta'),(0,'brown_terracotta'),(.23,'green_stained_glass')]:
    box(px+step*dz,y+yy,pz+step*dx,(.16,.19,.16),b,g)
  occ.add((x,z));counts['pitu_shelves']+=1;break
 if counts['pitu_shelves']>=14:break
arrival('pitu_sala',room,y,occ)
# Ícone: fictional show-apartment/common rooms; floor geometry retained, no
# claims about any actual apartment or private floor plan. Twelve levels.
g='icone_fictional_interiors';tower_rooms={}
for y in range(-1575,-1541,3):
 rooms=roommask(4335,-8010,28,y)
 floors=[]
 for k,room in rooms.items():
  if len(room)<90:continue
  # constrain to the two already modelled tower footprints with roof at ~-1540
  filtered={(x,z) for x,z in room if W.get(x,y-1,z)=='white_concrete' and W.top(x,z)[0]>=-1540 and 4305<=x<=4363 and -8027<=z<=-8000}
  if len(filtered)<90:continue
  floors.append(filtered)
 for k,room in enumerate(floors):
  occ=set()
  anchors=valid_anchor(room,y,occ,2)
  if not anchors:continue
  x,z=max(anchors,key=lambda p:sum((p[0]+dx,p[1]+dz) in room for dx in range(-3,4) for dz in range(-3,4)))
  # Floor levels get a coherent lounge plus dining/bedroom groups with walking aisles.
  lounge(x+.5,y,z+.5,g);reserve(occ,x,z,2);light(x,y+1,z);counts['icone_lounges']+=1
  for xx,zz in valid_anchor(room,y,occ,1):
   if any((xx+dx,zz+dz) in occ for dx in range(-1,2) for dz in range(-1,2)):continue
   if counts['icone_tables']<counts['icone_lounges'] and abs(xx-x)+abs(zz-z)>4:
    table(xx+.5,y,zz+.5,g,'oak_planks','light_gray_wool');reserve(occ,xx,zz,1);counts['icone_tables']+=1;break
  for xx,zz in valid_anchor(room,y,occ,1):
   if any((xx+dx,zz+dz) in occ for dx in range(-1,2) for dz in range(-1,2)):continue
   if abs(xx-x)+abs(zz-z)>5:
    bed(xx+.5,y,zz+.5,g);reserve(occ,xx,zz,1);counts['icone_bedrooms']+=1;break
  # One continuous 2-block-high internal partition with a wide entry is
  # added only on upper levels, well within existing floor area.
  if y>-1575:
   for xx,zz in sorted(room):
    if (xx,zz) in occ or not area(room,xx,zz,1):continue
    line=[(xx+i,zz) for i in range(5)]
    if not all(p in room and p not in occ and walk(*[p[0],y,p[1]]) for p in line):continue
    for px,pz in [line[0],line[-1]]:
     W.set(px,y,pz,'white_concrete');W.set(px,y+1,pz,'white_concrete');occ.add((px,pz))
    counts['icone_partitions']+=1;break
  counts['icone_levels']+=1
  tower_rooms[(y,k)]=room
  if y==-1575 and k==0:arrival('icone_lounge',room,y,occ)
  if y==-1557 and k==0:arrival('icone_upper_lounge',room,y,occ)
# Validate arrivals before saving. New displays use deterministic unique UUIDs.
assert len(uuids)==len(set(uuids))
for nm,(x,y,z) in arrivals.items():assert walk(math.floor(x),y,math.floor(z)),(nm,x,y,z)
records=W.write('manual_stage')
V={'counts':dict(counts),'new_displays':len(uuids),'arrivals':arrivals,'manual_modified_terrain_chunks':sum(k=='region' for k,*_ in records),'manual_modified_entity_chunks':sum(k=='entities' for k,*_ in records),'manual_regions':sorted({f'{k}/r.{cx//32}.{cz//32}.mca' for k,cx,cz,*_ in records})}
Path('manual_validation.json').write_text(json.dumps(V,indent=2));print(json.dumps(V,indent=2))
