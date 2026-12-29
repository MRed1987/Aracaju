"""Aruana resort-specific renovation, preserving the original city outside the site."""
from pathlib import Path
import sys,zipfile,shutil,hashlib,struct,collections,json,gzip,math,os,subprocess,random
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
from models import Decor
from scipy.ndimage import label,distance_transform_edt
PREFIX='saves/Aracaju Ultimate/'
BASE_SHA='9b034659964ebaf5ef3521b1217b9fe91859d42547a05f3f46d3f21cf8bdb7e2'
OUT='Aracaju_Aruana_Resort_Edition_v2.9.0.zip'
REG='r.5.3.mca'
# Site envelope follows existing hotel model, excludes mapped road and residential blocks.
POLY=[(2798,1659),(2826,1610),(2857,1610),(2877,1634),(2908,1635),(2914,1657),(2907,1685),(2895,1700),(2862,1692),(2830,1679)]
BOUNDS=(2798,2915,1610,1701)
def inside(x,z):
 hit=False
 for (a,b),(c,d) in zip(POLY,POLY[1:]+POLY[:1]):
  if (b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a:hit=not hit
 return hit
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def prepare(base,work):
 assert sha(base)==BASE_SHA
 src=work/'source';src.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(base) as z:
  for kind in ['region','entities']:
   p=src/kind/REG;p.parent.mkdir(exist_ok=True)
   p.write_bytes(z.read(PREFIX+kind+'/'+REG))
  for n in z.namelist():
   if n.startswith(PREFIX+'datapacks/') and not n.endswith('/') and ('aracaju' in n or 'explorer' in n):
    p=src/n[len(PREFIX):];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
  (src/'level.dat').write_bytes(z.read(PREFIX+'level.dat'))
class HotelWorld(World):
 def __init__(self,src):
  super().__init__(src);self.removed=collections.Counter();self.keep={}
 def existing(self):
  for cz in range(BOUNDS[2]//16,BOUNDS[3]//16+1):
   for cx in range(BOUNDS[0]//16,BOUNDS[1]//16+1):
    raw=read_region_chunk(self.region(cx,cz,'entities'),cx,cz)
    if raw:
     name,d=Reader(raw).root();original=listv(d,'Entities');keep=[]
     for e in original:
      tags=listv(e,'Tags');p=listv(e,'Pos')
      remove=bool(set(tags)&{'hotel_loungers','v21_aruana_parasol','v21_aruana_terrace','v21_aruana_lounge','aruana_guestroom_inspired'}) and len(p)==3 and inside(p[0],p[2])
      if remove:self.removed[tags[1]]+=1
      else:keep.append(e)
     if len(keep)!=len(original):
      d['Entities']=T(9,(10,keep));self.keep[cx,cz]=(raw,name,d)
     for e in keep:yield e
 def changes(self):
  for (cx,cz),c in self.chunks.items():
   if c.changed:yield 'region',cx,cz,c.raw,c.save()
  for cx,cz in self.keep.keys()|self.entities.keys():
   if (cx,cz) in self.keep:old,n,d=self.keep[cx,cz]
   else:
    old=read_region_chunk(self.region(cx,cz,'entities'),cx,cz)
    if old:n,d=Reader(old).root()
    else:n='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))}
   listv(d,'Entities').extend(self.entities.get((cx,cz),[]))
   yield 'entities',cx,cz,old,encode(n,d)
 def set(self,x,y,z,b,props=None):
  assert inside(x+.5,z+.5),(x,y,z,b)
  assert -1583<=y<=-1557
  super().set(x,y,z,b,props)
def main(base,work):
 src=work/'source';overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 w=HotelWorld(src);D=Decor(w);old=list(w.existing());stats=collections.Counter();arrivals={}
 rng=random.Random(92154)
 # Roof tiles: preserve the existing sloped footprint and the material/state of every non-roof block.
 for z in range(BOUNDS[2],BOUNDS[3]):
  for x in range(BOUNDS[0],BOUNDS[1]):
   if not inside(x+.5,z+.5):continue
   y,b=w.top(x,z)
   if not (-1573<=y<=-1560) or b not in {'smooth_sandstone','cut_sandstone_slab','smooth_stone_slab','sandstone','sandstone_slab'}:continue
   # Only mapped sandstone roofs, not paved plaza or unrelated structure.
   if b=='smooth_stone_slab' and sum(w.top(x+dx,z+dz)[1] in {'smooth_sandstone','cut_sandstone_slab'} for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])<2:continue
   if 'slab' in b:
    sec=w.chunk(x//16,z//16).sections[y//16];st=sec.palette[sec.decode()[y%16,z%16,x%16]]
    props={k:v[1] for k,v in get(st,'Properties',{}).items()};w.set(x,y,z,'mud_brick_slab',props);stats['roof_tile_slabs']+=1
   else:
    material=['terracotta','terracotta','terracotta','white_terracotta','mud_bricks'][rng.randrange(5)]
    w.set(x,y,z,material);stats['roof_tiles']+=1
 # Organic pool: retain water coordinates while extending rounded lobes, using
 # shallow sloped blue-tile basin, travertine-style pavers and submerged lamps.
 px0,px1,pz0,pz1=2875,2902,1655,1679
 plants={'short_grass','tall_grass','fern','dead_bush','dandelion','poppy','grass_block','dirt','coarse_dirt','moss_block'}
 nature=plants|{'sand','water','smooth_sandstone','cut_sandstone','light_blue_concrete','cyan_concrete','blue_concrete','stone','smooth_stone','polished_andesite'}
 def clear_column(x,z):
  return all(w.get(x,y,z) in AIR|nature or 'leaves' in w.get(x,y,z) for y in range(-1578,-1573))
 oldpool={(x,z) for x in range(px0,px1) for z in range(pz0,pz1) if w.get(x,-1578,z)=='water'}
 assert len(oldpool)>45,('pool missing',len(oldpool))
 pool=set(oldpool)
 for z in range(pz0,pz1):
  for x in range(px0,px1):
   u=x+.5-2887.8;v=z+.5-1667.2
   # Two smooth lobes; western notch leaves a rounded bar island at water's edge.
   shape=min(((u+1.6)/8.7)**2+((v-1.6)/5.9)**2,((u-1.8)/6.7)**2+((v+3.1)/5.8)**2)
   notch=((u+6.6)/3.3)**2+((v+1.8)/3.7)**2<1
   if shape<=1 and not notch and inside(x+.5,z+.5) and clear_column(x,z):pool.add((x,z))
 # Keep only contiguous water body; no unconnected artificial puddles.
 def near(p,others,d):
  x,z=p;return any((x+xx,z+zz) in others for xx in range(-d,d+1) for zz in range(-d,d+1) if xx*xx+zz*zz<=d*d)
 reach=set(oldpool);todo=set(pool)-reach
 while True:
  new={p for p in todo if near(p,reach,1)}
  if not new:break
  reach|=new;todo-=new
 pool=reach
 deck=set()
 for z in range(pz0-2,pz1+2):
  for x in range(px0-2,px1+2):
   if (x,z) in pool or not near((x,z),pool,4) or not inside(x+.5,z+.5):continue
   if not clear_column(x,z):continue
   deck.add((x,z))
 for x,z in sorted(pool):
  edge=any((x+dx,z+dz) not in pool for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])
  deep=not edge and all((x+dx,z+dz) in pool for dx in [-1,0,1] for dz in [-1,0,1])
  floor=-1580 if deep else -1579
  w.set(x,floor,z,'light_blue_concrete' if (x+z)%8 else 'cyan_concrete')
  if deep:w.set(x,-1579,z,'water',{'level':'0'})
  w.set(x,-1578,z,'water',{'level':'0'})
  for y in range(-1577,-1574):
   if w.get(x,y,z) in plants:w.set(x,y,z,'air')
  if deep and (x*7+z*13)%31==0:w.set(x,floor,z,'sea_lantern')
  stats['pool_water_surface_m2']+=1
 for x,z in sorted(deck):
  rim=near((x,z),pool,1)
  # Never clear a roof, tree trunk or existing structure.
  if w.get(x,-1577,z) in plants:w.set(x,-1577,z,'air')
  w.set(x,-1579,z,'sandstone')
  material='smooth_sandstone' if rim or (x*17+z*9)%6 else 'cut_sandstone'
  w.set(x,-1578,z,material);stats['pool_deck_m2']+=1
 # Ensure new pool doesn't flow into neighbouring ground; every open boundary
 # receives the narrow stone rim where no existing solid block exists.
 for x,z in sorted(pool):
  for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)]:
   a,b=x+dx,z+dz
   if (a,b) not in pool and inside(a+.5,b+.5) and w.get(a,-1578,b) in AIR|plants:
    w.set(a,-1578,b,'smooth_sandstone');w.set(a,-1579,b,'sandstone')
 # Fine deck furniture only on genuine, clear deck cells; no objects in water.
 occupied=set()
 for e in old:
  p=listv(e,'Pos')
  if len(p)==3 and -1578.3<=p[1]<=-1573 and inside(p[0],p[2]):
   occupied.add((math.floor(p[0]),math.floor(p[2])))
 def walk(x,y,z):
  return w.get(x,y,z) in AIR and w.get(x,y+1,z) in AIR and w.get(x,y-1,z) not in AIR|{'water','lava'}
 def cells(x,z,r):return {(x+dx,z+dz) for dx in range(-r,r+1) for dz in range(-r,r+1)}
 def valid_deck(x,z,r):
  return cells(x,z,r)<=deck and not (cells(x,z,r)&occupied) and all(walk(a,-1577,b) for a,b in cells(x,z,r))
 # Circular reddish wet-bar pavilion on the existing dry area nearest pool.
 bar=None
 for x,z in sorted(deck,key=lambda q:(q[0]-2881)**2+(q[1]-1664)**2):
  if valid_deck(x,z,1) and not any((a,b) in occupied or not walk(a,-1577,b) for a,b in cells(x,z,1)):
   bar=(x,z);break
 if bar:
  x,z=bar;f=D.local(x+.5,-1577,z+.5,0,'bar_molhado')
  for k in range(12):
   t=2*math.pi*k/12;u,v=math.cos(t),math.sin(t)
   if k not in [5,6,7]:
    f(u*1.52,.47,v*1.52,(.85,.89,.23),'red_terracotta',rot=90-math.degrees(t))
    f(u*1.57,.96,v*1.57,(.87,.11,.43),'spruce_planks',rot=90-math.degrees(t))
   if k%3==0:f(u*1.59,1.42,v*1.59,(.14,2.80,.14),'dark_oak_planks')
   for j in range(9):
    r=.12+j*.23;f(u*r,3.54-r*.33,v*r,(.27,.13,max(.09,r*.57)),'mud_bricks',rot=-math.degrees(t))
  f(0,3.58,0,(.25,.18,.25),'terracotta')
  f(0,.52,0,(1.2,.95,.6),'spruce_planks');f(0,1.04,0,(1.29,.1,.69),'smooth_quartz')
  for i,b in enumerate(['green_stained_glass','brown_stained_glass','lime_stained_glass','white_stained_glass']):
   f(-.45+.30*i,1.22,0,(.13,.30,.13),b)
  occupied|=cells(x,z,2);stats['wet_bar']=1
 # Distinctive pool waterfall structure, supported by dry pool rim.
 # Decorative geometry matches the visible red/turquoise column rather than claiming exact dimensions.
 rim=[p for p in deck if near(p,pool,1) and not p in occupied and walk(p[0],-1577,p[1])]
 if rim:
  x,z=min(rim,key=lambda p:(p[0]-2881)**2+(p[1]-1667)**2);f=D.local(x+.5,-1577,z+.5,0,'waterfall')
  f(0,.77,0,(.58,1.54,.58),'red_terracotta');f(0,1.56,0,(.75,.13,.75),'warped_planks')
  f(0,1.71,0,(1.40,.17,1.40),'cyan_terracotta');f(0,1.84,0,(1.07,.12,1.07),'red_terracotta')
  for a in range(8):
   t=a*math.pi/4;f(.58*math.cos(t),1.01,.58*math.sin(t),(.07,1.10,.07),'light_blue_stained_glass')
  occupied.add((x,z));stats['waterfall_feature']=1
 for x,z in sorted(deck,key=lambda p:(p[1],p[0])):
  if valid_deck(x,z,1) and stats['loungers']<12:
   yaw=0 if abs(z-1667)>abs(x-2888) else 90
   D.lounger(x+.5,-1577,z+.5,yaw);occupied|=cells(x,z,1);stats['loungers']+=1
   if stats['loungers']%2==1 and stats['parasols']<6:
    D.parasol(x+.5,-1577,z+.5);stats['parasols']+=1
 # Garden paths follow the hotel model's actual lawns and existing flat ground.
 # Rather than laying a new road, use a sinuous pedestrian loop and plant edges.
 def garden_clear(x,z):
  if not inside(x+.5,z+.5) or w.top(x,z)[0]>-1576:return False
  return w.get(x,-1578,z) in plants and w.get(x,-1577,z) in AIR|plants and w.get(x,-1576,z) in AIR|plants
 path=set()
 for t in np.linspace(0,1,80):
  x=round(2896+9*t+2.6*math.sin(t*math.pi*2));z=round(1662-23*t)
  for dx,dz in [(0,0),(1,0),(0,1),(-1,0)]:
   a,b=x+dx,z+dz
   if garden_clear(a,b):
    if w.get(a,-1577,b) in plants:w.set(a,-1577,b,'air')
    w.set(a,-1578,b,'smooth_sandstone' if (a+b)%4 else 'cut_sandstone');path.add((a,b))
 stats['garden_path_m2']=len(path)
 for x,z in sorted(path):
  for a,b in [(x-2,z),(x+2,z),(x,z-2),(x,z+2)]:
   if not garden_clear(a,b) or (a,b) in occupied or (a,b) in path:continue
   if (a*13+b*7)%7==0:
    w.set(a,-1578,b,'moss_block')
    w.set(a,-1577,b,['flowering_azalea','azalea','fern','pink_tulip'][rng.randrange(4)])
    stats['garden_plantings']+=1;occupied.add((a,b))
   elif (a*37+b*13)%27==0:
    D.lantern(a+.5,-1577,b+.5);w.set(a,-1576,b,'light',{'level':'13','waterlogged':'false'});occupied.add((a,b));stats['garden_lanterns']+=1
 # Detect existing covered floor areas. The original wall and window grid stays
 # intact; no private room layout is claimed. Furnish only clear, covered cells.
 x0,x1,z0,z1=BOUNDS
 rooms=[]
 for y in [-1577,-1573,-1572,-1571,-1570]:
  mask=np.zeros((z1-z0,x1-x0),bool)
  for z in range(z0,z1):
   for x in range(x0,x1):
    if not inside(x+.5,z+.5) or not walk(x,y,z):continue
    floor=w.get(x,y-1,z);h,roof=w.top(x,z)
    if floor in plants|{'stone','water','sand','gravel'} or h<y+2 or 'leaves' in roof or 'log' in roof:continue
    # A ceiling within 10 m prevents exterior locations beneath tall foliage.
    if not any(w.get(x,yy,z) not in AIR and 'leaves' not in w.get(x,yy,z) for yy in range(y+2,min(y+10,-1557))):continue
    mask[z-z0,x-x0]=True
  lab,n=label(mask)
  for i in range(1,n+1):
   r={(int(x+x0),int(z+z0)) for z,x in np.argwhere(lab==i)}
   if len(r)>=8:rooms.append((y,r))
 # Existing display centres reserve cells at the matching floor, including restaurant diners.
 used=collections.defaultdict(set)
 for e in old:
  p=listv(e,'Pos')
  if len(p)==3:
   for y in [-1577,-1573,-1572,-1571,-1570]:
    if y-.05<=p[1]<y+2.0:used[y].add((math.floor(p[0]),math.floor(p[2])))
 for y,r in sorted(rooms,key=lambda t:(t[0],min(t[1]))):
  # Restaurant stays existing, do not displace seated vanilla NPCs.
  cx=sum(x for x,z in r)/len(r);cz=sum(z for x,z in r)/len(r)
  if (2860<cx<2874 and 1646<cz<1662) or (cx>2875 and 1652<cz<1680):continue
  if len(r)>450:continue
  free=r-used[y]
  anchors=[(x,z) for x,z in sorted(free) if cells(x,z,1)<=free]
  if not anchors:
   if len(r)<=20 and len(free)>=5:
    for x,z in sorted(free):
     if all((x+dx,z) in free for dx in [-1,0,1]) and (x,z-1) in free:
      D.bathroom(x+.5,y,z+.5);used[y]|=cells(x,z,1)&r;stats['bathroom_vanities']+=1;break
   continue
  # Bed against a nearby wall, with a remaining unoccupied walkway.
  x,z=max(anchors,key=lambda p:(sum((p[0]+dx,p[1]+dz) in r for dx in [-2,-1,0,1,2] for dz in [-2,-1,0,1,2]),-p[0],-p[1]))
  if len(r)>=16 and len(r)<=85:
   # Orient headboard toward the closest room boundary.
   dirs=[(0,1,0),(1,0,90),(0,-1,180),(-1,0,270)]
   dx,dz,yaw=min(dirs,key=lambda d:next((i for i in range(2,15) if (x+d[0]*i,z+d[1]*i) not in r),15))
   D.bed(x+.5,y,z+.5,yaw);used[y]|=cells(x,z,1);stats['guestrooms']+=1
   for a,b in sorted(r-used[y],key=lambda p:(p[0]-x)**2+(p[1]-z)**2,reverse=True):
    if cells(a,b,1)<=r-used[y]:
     D.desk(a+.5,y,b+.5,yaw);used[y]|=cells(a,b,1);stats['guestroom_desks']+=1;break
   for a,b in sorted(r-used[y]):
    if (a,b) in used[y] or not walk(a,y,b):continue
    arrivals.setdefault('guestroom',[a+.5,y,b+.5]);break
  elif len(r)>85:
   D.sofa(x+.5,y,z+.5,0);used[y]|=cells(x,z,1);stats['lobby_seating_groups']+=1
   for a,b in sorted(r-used[y]):
    if cells(a,b,1)<=r-used[y] and stats['dining_tables']<12:
     D.table(a+.5,y,b+.5,'mare_breakfast',True);used[y]|=cells(a,b,1);stats['dining_tables']+=1
  if w.get(x,y+2,z) in AIR:w.set(x,y+2,z,'light',{'level':'13','waterlogged':'false'})
 # Pool arrival remains a genuine clear location and allows the original tour to work.
 for x,z in sorted(deck,key=lambda p:((p[0]-2897)**2+(p[1]-1674)**2)):
  if (x,z) not in occupied and walk(x,-1577,z):
   arrivals['pool']=[x+.5,-1577,z+.5];break
 assert stats['pool_water_surface_m2']>len(oldpool) and stats['roof_tiles']+stats['roof_tile_slabs']>100,stats
 assert stats['guestrooms']>=3,stats
 # Write only changed region and entity streams, verify all other chunks remain
 # byte-identical and every changed chunk re-parses into valid NBT.
 records=list(w.changes());groups=collections.defaultdict(dict)
 for kind,cx,cz,prev,new in records:
  assert (cx//32,cz//32)==(5,3)
  Reader(new).root();groups[kind][cx%32+32*(cz%32)]=new
 for kind,up in groups.items():
  p=src/kind/REG;q=root/kind/REG;rewrite_region(p,up,q)
  for i in range(1024):
   cx,cz=160+i%32,96+i//32
   target=up.get(i)
   if target is None:target=read_region_chunk(p,cx,cz)
   assert read_region_chunk(q,cx,cz)==target,(kind,cx,cz)
 # Update title and add vanilla travel shortcuts in separate datapack (no mods).
 n,d=Reader(gzip.decompress((src/'level.dat').read_bytes())).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Aruanã Resort v2.9.0')
 # Existing datapacks remain enabled; include separate hotel tour pack.
 packs=get(a,'DataPacks');enabled=listv(packs,'Enabled')
 if 'file/aruana_resort' not in enabled:enabled.append('file/aruana_resort')
 (root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 pack=root/'datapacks/aruana_resort';write(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aruana Resort — hotel shortcuts'}})
 fn=pack/'data/aruana/function';fn.mkdir(parents=True,exist_ok=True)
 for name,p in arrivals.items():
  (fn/(name+'.mcfunction')).write_text(f'tp @s {p[0]} {p[1]} {p[2]}\n')
 if arrivals:
  lines=['tellraw @s '+json.dumps({'text':'Aruanã Eco Praia Hotel','color':'gold','bold':True},ensure_ascii=False)]
  for name in arrivals:lines.append('tellraw @s '+json.dumps({'text':'  '+name.title(),'color':'aqua','clickEvent':{'action':'run_command','value':'/function aruana:'+name}},ensure_ascii=False))
  (fn/'tour.mcfunction').write_text('\n'.join(lines)+'\n')
 report={'source_sha256':BASE_SHA,'old_pool_surface_m2':len(oldpool),'hotel_stats':dict(stats),'added_display_parts':sum(D.counts.values()),'display_groups':dict(D.counts),'removed_previous_hotel_displays':dict(w.removed),'terrain_chunks_changed':len(groups['region']),'entity_chunks_changed':len(groups['entities']),'changed_blocks':sum(c.edits for c in w.chunks.values()),'all_other_chunks_in_edited_regions_byte_identical':True,'samples':D.samples,'arrivals':arrivals,'bounds':BOUNDS,'actual_pool_sample':list(next(iter(pool))), 'arrival_blocks':{name:[w.get(math.floor(p[0]),math.floor(p[1])+i,math.floor(p[2])) for i in [0,1]] for name,p in arrivals.items()}}
 write(work/'hotel_validation.json',report);write(overlay/'hotel_validation.json',report);print('RESORT VERIFIED',json.dumps(report,ensure_ascii=False),flush=True)
 # Export the actual changed world for the visualisation. 
 from preview import render
 render(w,old,D,work,overlay,arrivals)
def package(base,work):
 overlay=work/'overlay';out=work/OUT
 files=[p.relative_to(overlay).as_posix() for p in sorted(overlay.rglob('*')) if p.is_file()]
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*files],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()}
  assert old.keys()<=new.keys();unchanged=0;terrain=0
  for name,i in old.items():
   if name not in files:assert(i.CRC,i.file_size)==(new[name].CRC,new[name].file_size);unchanged+=1
   if '/region/' in name and name.endswith('.mca') and name not in files:terrain+=1
  assert terrain==1431
  for n in files:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain};assert report['bytes']<2_000_000_000
 write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 mode,base,work=sys.argv[1:];globals()[mode](Path(base),Path(work))
