"""Second, denser fictitious interior fit-out of two modelled tower shells.
No real residential plans are used. Existing block/display positions and
tour arrivals are reserved; the exterior geometry and arrival clearance remain unchanged."""
from pathlib import Path
src=Path('manual.py').read_text();exec(src[:src.index('# Aruanã:')])
V=json.loads(Path('living_city_validation.json').read_text())
g='icone_fictional_detail'
# Reserve every existing display's horizontal footprint on its floor, rather
# than allowing new furniture to clip into the modular furnishings.
floorocc=collections.defaultdict(set)
for cx in range(4305//16,4364//16+1):
 for cz in range(-8028//16,-7999//16+1):
  raw=read_region_chunk(W.region(cx,cz,'entities'),cx,cz)
  if raw:
   for e in listv(Reader(raw).root()[1],'Entities'):
    if 'icone_fictional_interiors' not in listv(e,'Tags'):continue
    x,y,z=listv(e,'Pos');level=-1575+3*math.floor((y+1575)/3)
    s=np.array(listv(get(e,'transformation'),'scale'))
    # For thin furniture components, the square bounding box is conservative.
    r=max(s[0],s[2])/2+.13
    for xx in range(math.floor(x-r),math.floor(x+r)+1):
     for zz in range(math.floor(z-r),math.floor(z+r)+1):floorocc[level].add((xx,zz))
for k,(x,y,z) in V['arrivals'].items():
 if k.startswith('icone'):reserve(floorocc[y],math.floor(x),math.floor(z),1)
for sh in V['icone_indoor_shafts']:
 for y in range(-1575,-1541,3):reserve(floorocc[y],sh['ladder_x'],sh['ladder_z'],1)
def kitchen(x,y,z,axis):
 R=Rotation.from_euler('y',90 if axis else 0,degrees=True).as_matrix()
 def d(u,h,v,s,b):disp(np.array([x,y,z])+R@np.array([u,h,v]),s,b,g,90 if axis else 0)
 for u in [-1,0,1]:
  d(u,.43,0,(.96,.84,.64),'stripped_oak_wood');d(u,.88,0,(.98,.11,.73),'smooth_quartz')
  d(u,.47,-.33,(.72,.045,.055),'iron_block')
 # Sink, hob and backsplash.
 d(-1,.965,0,(.52,.04,.45),'iron_block');d(-1,1.10,.24,(.064,.28,.065),'iron_block');d(-1,1.23,.14,(.064,.064,.24),'iron_block')
 d(0,.965,0,(.61,.045,.52),'black_concrete')
 for u in [-.15,.15]:
  for v in [-.13,.13]:d(u,1.0,v,(.17,.026,.17),'gray_concrete')
 d(0,.50,-.34,(.60,.53,.06),'black_concrete')
 # Wall cupboards and a compact tall refrigerator.
 for u in [-1,0]:
  d(u,1.71,.12,(.94,.53,.39),'white_concrete');d(u,1.63,-.085,(.31,.04,.045),'iron_block')
 d(1,1.44,0,(.72,.92,.62),'light_gray_concrete');d(1,1.55,-.33,(.07,.42,.055),'iron_block')
def desk(x,y,z):
 box(x,y+.69,z,(1.25,.12,.65),'oak_planks',g)
 for a in [-.53,.53]:
  for b in [-.25,.25]:box(x+a,y+.31,z+b,(.085,.64,.085),'dark_oak_planks',g)
 box(x,y+.82,z+.13,(.46,.04,.32),'dark_gray_concrete' if False else 'gray_concrete',g)
 box(x,y+1.07,z+.21,(.50,.46,.045),'black_concrete',g);box(x,y+.84,z+.10,(.22,.04,.13),'iron_block',g)
 chair(x,y,z-.83,180,g,'oak_planks','cyan_wool')
def cabinet(x,y,z,angle):
 for h in [.35,1.04,1.72]:box(x,y+h,z,(.83,.62,.40),'oak_planks',g,angle);box(x,y+h,z-.22 if angle==0 else z,(.29,.045,.04),'iron_block',g,angle)
def safe_floor(x,y,z):return W.get(x,y-1,z)=='white_concrete' and W.get(x,y,z) in AIR and W.get(x,y+1,z) in AIR
for y in range(-1575,-1541,3):
 for xa,xb in [(4308,4332),(4340,4362)]:
  cells={(x,z) for x in range(xa,xb) for z in range(-8026,-8000) if safe_floor(x,y,z)}
  if len(cells)<100:continue
  occ=floorocc[y]
  # Long internal partitions. Enclosure is only used where existing rooms
  # support a full wall segment, with two continuously open central cells.
  for axis in [0,1]:
   candidates=[]
   coords=range(-8025,-8001) if axis==0 else range(xa+1,xb-1)
   for c in coords:
    line=sorted(((x,z) for x,z in cells if (z if axis==0 else x)==c),key=lambda p:p[0] if axis==0 else p[1])
    spans=[];span=[]
    for p in line:
     if span and abs(p[0]-span[-1][0])+abs(p[1]-span[-1][1])!=1:spans.append(span);span=[]
     span.append(p)
    if span:spans.append(span)
    for span in spans:
     if not 6<=len(span)<=20:continue
     # Perpendicular free cells near the central doorway on both sides.
     mid=len(span)//2;opening=set(span[mid-1:mid+1]);walls=[p for p in span if p not in opening]
     if any(p in occ for p in walls) or any(p in occ for p in opening):continue
     if any(not ({(x,z-1),(x,z+1)}<=cells if axis==0 else {(x-1,z),(x+1,z)}<=cells) for x,z in opening):continue
     # Prefer a wall separating the usable plan rather than a tiny niche.
     score=min(mid,len(span)-mid)*5 + len(span)
     candidates.append((score,span,opening,walls))
   if not candidates:continue
   _,span,opening,walls=max(candidates,key=lambda x:x[0])
   # Use the same restrained palette, with two broad openings.
   for x,z in walls:
    W.set(x,y,z,'light_gray_terracotta');W.set(x,y+1,z,'white_concrete');occ.add((x,z));cells.remove((x,z))
   occ.update(opening);counts['new_partition_runs']+=1
  # Compact kitchen along a boundary, with a continuous aisle in front.
  done=False
  for x,z in sorted(cells):
   for axis in [0,1]:
    row=[(x+i*(not axis),z+i*axis) for i in [-1,0,1]]
    if not all(p in cells and p not in occ for p in row):continue
    if not all((a+(1 if axis else 0),b+(0 if axis else 1)) in cells for a,b in row):continue
    if not all((a-(1 if axis else 0),b-(0 if axis else 1)) not in cells for a,b in row):continue
    kitchen(x+.5,y,z+.5,axis);occ.update(row);counts['new_kitchens']+=1;done=True;break
   if done:break
  # A second bedroom (often on the other side of a new partition).
  anchors=valid_anchor(cells,y,occ,1)
  if anchors:
   x,z=max(anchors,key=lambda p:sum((p[0]+dx,p[1]+dz) in cells for dx in range(-2,3) for dz in range(-2,3)))
   bed(x+.5,y,z+.5,g);reserve(occ,x,z,1);counts['extra_bedrooms']+=1
  # Additional aligned sitting area, office desk and built-in cabinets.
  for x,z in valid_anchor(cells,y,occ,2)[:1]:
   lounge(x+.5,y,z+.5,g);reserve(occ,x,z,2);counts['extra_lounges']+=1
  for x,z in valid_anchor(cells,y,occ,1)[:1]:
   desk(x+.5,y,z+.5);reserve(occ,x,z,1);counts['new_desks']+=1
  cabinets=0;plants=0
  for x,z in sorted(cells):
   if (x,z) in occ:continue
   d=next((i for i,(dx,dz) in enumerate([(0,1),(1,0),(0,-1),(-1,0)]) if (x+dx,z+dz) not in cells and W.get(x+dx,y,z+dz) not in AIR),None)
   if d is None:continue
   if cabinets<4 and (x+z)%3==0:
    cabinet(x+.5,y,z+.5,90 if d in (1,3) else 0);occ.add((x,z));cabinets+=1;counts['new_cabinets']+=1
   elif plants<2 and (x+z)%4==0:
    planter(x+.5,y,z+.5,g);occ.add((x,z));plants+=1;counts['new_planters']+=1
   if cabinets>=4 and plants>=2:break
  # Small textured carpet areas where the circulation remains clear.
  rugs=0
  for x,z in sorted(cells):
   if rugs>=2:break
   area2={(x,z),(x+1,z),(x,z+1),(x+1,z+1)}
   if area2<=cells and not area2&occ and (x+z)%5==0:
    for xx,zz in area2:
     if W.get(xx,y,zz) in AIR:W.set(xx,y,zz,['light_gray_carpet','cyan_carpet','brown_carpet'][(y+1575)//3%3])
    occ.update(area2);rugs+=1;counts['new_rug_tiles']+=4
  counts['refit_floor_areas']+=1
for k,(x,y,z) in V['arrivals'].items():
 if k.startswith('icone'):assert walk(math.floor(x),y,math.floor(z)),k
rec=W.write('icone_detail_stage')
assert len(uuids)==len(set(uuids))
changed={f'{kind}/r.{cx//32}.{cz//32}.mca' for kind,cx,cz,*_ in rec}
assert changed<=set(V['manual_regions'])
# Recheck changed manual chunks and new entity UUIDs from the original base.
import zipfile
base=zipfile.ZipFile('base.zip');terrain=0;entity=0;ids=[]
# Terrain generic results in same region are not manual; count only protected
prot={tuple(map(int,l.split())) for l in Path('protected_chunks.txt').read_text().splitlines()}
for n in V['manual_regions']:
 path=W.root/n;kind=Path(n).parent.name;rx,rz=map(int,path.name.split('.')[1:3])
 orig=base.read('saves/Aracaju Ultimate/'+n)
 for i in range(1024):
  cx,cz=rx*32+i%32,rz*32+i//32
  if kind=='region' and (cx,cz) not in prot:continue
  loc=struct.unpack_from('>I',orig,i*4)[0]
  a=None
  if loc:
   off=(loc>>8)*4096;size=struct.unpack_from('>I',orig,off)[0];a=zlib.decompress(orig[off+5:off+4+size])
  b=read_region_chunk(path,cx,cz)
  if a==b:continue
  if kind=='region':terrain+=1
  else:
   A=listv(Reader(a).root()[1],'Entities') if a else [];C=listv(Reader(b).root()[1],'Entities')
   assert A==[e for e in C if 'aracaju_v24' not in listv(e,'Tags')]
   ids.extend(get(e,'UUID') for e in C if 'aracaju_v24' in listv(e,'Tags'));entity+=1
assert len(ids)==len(set(ids))==V['new_displays']+len(uuids)
V['counts'].update(counts);V['new_displays']=len(ids);V['actual_manual_terrain_chunks']=terrain;V['actual_manual_entity_chunks']=entity
Path('living_city_validation.json').write_text(json.dumps(V,indent=2));Path('package/living_city_validation.json').write_text(json.dumps(V,indent=2))
for name in ['README_EN.txt','LAES-MIG.txt']:
 p=Path('package')/name;s=p.read_text();s=s.replace('3,245',f'{len(ids):,}');p.write_text(s)
print('Detailed Ícone:',counts,'new displays',len(uuids),'total',len(ids),'manual terrain/entity chunks',terrain,entity)
