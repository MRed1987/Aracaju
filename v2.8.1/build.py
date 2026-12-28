"""Recover additional verified compact room inventory without changing terrain."""
from pathlib import Path
import sys,zipfile,shutil,hashlib,struct,collections,re,json,uuid,gzip,math,os,subprocess
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
BASE_SHA='07e71278a8500527216c807b18e687681687bda1e7c7d567a7840056a636ac26'
PREFIX='saves/Aracaju Ultimate/'
OUT='Aracaju_Ultimate_Citywide_Renewal_v2.8.1.zip'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def prepare(base,work):
 assert sha(base)==BASE_SHA
 src=work/'source';src.mkdir(parents=True,exist_ok=True)
 protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 with zipfile.ZipFile(base) as z:
  rows=[list(map(int,l.split())) for l in z.read('renewal_region_audit.tsv').decode().splitlines()]
  targets=[r for r in rows if r[8]>0];assert targets and sum(r[8] for r in rows)==14156
  for n in z.namelist():
   if n.startswith(PREFIX+'entities/') and n.endswith('.mca'):
    rx,rz=map(int,re.fullmatch(r'r\.(-?\d+)\.(-?\d+)\.mca',Path(n).name).groups())
    with z.open(n) as f:h=f.read(4096)
    for i,loc in enumerate(struct.unpack('>1024I',h)):
     if loc:protected.add((rx*32+i%32,rz*32+i//32))
  for r in targets:
   n=f'r.{r[0]}.{r[1]}.mca'
   with z.open(PREFIX+'region/'+n) as a,(src/n).open('wb') as b:shutil.copyfileobj(a,b,1024*1024)
 (work/'protected_chunks.txt').write_text(''.join(f'{x} {z}\n' for x,z in sorted(protected)))
 write(work/'target_report.json',{'prior_detected_empty_areas':14156,'target_regions':len(targets)})
 print('Target regions with previously unresolved floor areas:',len(targets),flush=True)
class Saved(World):
 def __init__(self,src):super().__init__(src.parent);self.src=src
 def region(self,x,z,kind='region'):return self.src/f'r.{x//32}.{z//32}.mca'
def wall(n):return (n.startswith('polished_') and not n.endswith(('_slab','_stairs'))) or any(k in n for k in ('concrete','terracotta','planks','glass','wool','stone','quartz','bricks','andesite','diorite','granite','sandstone','iron_block','calcite','deepslate_tiles','mud_bricks'))
def parts(theme,mode):
 wood=['dark_oak_planks','spruce_planks','birch_planks','jungle_planks'][theme]
 # Coordinates (along wall, height above floor, depth inward from wall).
 if mode=='wall':
  return [(wood,(.12,1.12,.02),(.76,.09,.19)),('bookshelf',(.19,1.21,.025),(.43,.30,.15)),('white_terracotta',(.68,1.21,.045),(.13,.21,.13)),('azalea_leaves',(.655,1.42,.03),(.18,.16,.17))]
 return [(wood,(.12,.03,.02),(.76,.48,.21)),('smooth_quartz',(.10,.51,.015),(.80,.075,.22)),('bookshelf',(.21,.585,.04),(.38,.25,.16)),('terracotta',(.70,.585,.04),(.12,.20,.14))]
def geometry(d,pos,size):
 u,h,v=pos;w,H,depth=size
 if d==0:return [1-v-depth,h,u],[depth,H,w] # east
 if d==1:return [u,h,1-v-depth],[w,H,depth] # south
 if d==2:return [v,h,u],[depth,H,w] # west
 return [u,h,v],[w,H,depth] # north
def disp(x,y,z,d,theme,mode,i,part):
 name,pos,s=part;t,sz=geometry(d,pos,s);assert all(0<=a and a+b<=1.00001 for a,b in zip([t[0],t[2]],[sz[0],sz[2]])) and t[1]+sz[1]<2
 uid=uuid.uuid5(uuid.NAMESPACE_URL,f'aracaju-v281/{x}/{y}/{z}/{d}/{i}')
 e={'id':T(8,'minecraft:block_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,[x+.5,float(y),z+.5])),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v281','renewal_compact_inventory'])),'Invulnerable':T(1,1),'NoGravity':T(1,1),'block_state':T(10,state(name)),'transformation':T(10,{'translation':T(9,(5,[t[0]-.5,t[1],t[2]-.5])),'scale':T(9,(5,sz)),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'billboard':T(8,'fixed'),'view_range':T(5,.35),'width':T(5,1.5),'height':T(5,2.),'shadow_radius':T(5,0.)}
 return e,uid
def build(base,work):
 src=work/'source';overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 s={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',(work/'rescue.log').read_text().splitlines()[-1])}
 assert s['errors']==0 and s['empty']==s['shelves']+s['unresolved'] and s['shelves']>0
 prot={tuple(map(int,l.split())) for l in (work/'protected_chunks.txt').read_text().splitlines()}
 groups=collections.defaultdict(list);locations=set();ids=set();sample=None;counter=collections.Counter()
 for l in (work/'scan/shelves.tsv').read_text().splitlines():
  x,y,z,d,t,a,mode=l.split();x,y,z,d,t,a=map(int,(x,y,z,d,t,a));assert (x,y,z) not in locations
  locations.add((x,y,z));groups[(x//512,z//512)].append((x,y,z,d,t,a,mode))
 assert len(locations)==s['shelves']
 with zipfile.ZipFile(base) as original:
  names=set(original.namelist())
  for rx,rz in sorted(groups):
   w=Saved(src);region=f'r.{rx}.{rz}.mca';basepath=work/'old_entities'/region;basepath.parent.mkdir(exist_ok=True)
   n=PREFIX+'entities/'+region
   basepath.write_bytes(original.read(n) if n in names else bytes(8192));up=collections.defaultdict(list)
   for x,y,z,d,t,a,mode in groups[(rx,rz)]:
    dx,dz=[(1,0),(0,1),(-1,0),(0,-1)][d]
    assert (x//16,z//16) not in prot
    assert w.get(x,y,z) in AIR or w.get(x,y,z).endswith('_carpet')
    assert w.get(x,y+1,z) in AIR
    b=w.get(x+dx,y+(mode=='wall'),z+dz)
    assert wall(b) and (mode!='wall' or 'glass' not in b),(x,y,z,b)
    for i,part in enumerate(parts(t,mode)):
     e,uid=disp(x,y,z,d,t,mode,i,part);assert uid not in ids;ids.add(uid);up[x%512//16+32*(z%512//16)].append(e)
     if not sample:sample={'uuid':str(uid),'pos':[x,y,z],'block':part[0],'mode':mode,'area':a,'direction':d,'theme':t}
    counter[mode]+=1
   changes={}
   for i,es in up.items():
    cx,cz=rx*32+i%32,rz*32+i//32
    assert read_region_chunk(basepath,cx,cz) is None,'existing entity chunk should be protected'
    d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,es))}
    changes[i]=encode('',d)
   dst=root/'entities'/region;rewrite_region(basepath,changes,dst)
   h=basepath.read_bytes()[:4096]
   for i,loc in enumerate(struct.unpack('>1024I',h)):
    if loc:
     cx,cz=rx*32+i%32,rz*32+i//32
     assert i not in changes and read_region_chunk(basepath,cx,cz)==read_region_chunk(dst,cx,cz)
   for i,data in changes.items():assert read_region_chunk(dst,rx*32+i%32,rz*32+i//32)==data
   basepath.unlink()
  n,d=Reader(gzip.decompress(original.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Citywide Renewal v2.8.1');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 report={'baseline_sha256':BASE_SHA,'scan':s,'placements':dict(counter),'display_entities':len(ids),'modified_entity_regions':len(groups),'all_existing_entity_chunks_preserved':True,'terrain_changes':0,'sample':sample}
 write(overlay/'compact_inventory_validation.json',report);write(work/'compact_inventory_validation.json',report);print('BUILD VERIFIED',json.dumps(report),flush=True)
 # Render actual model parts as an honest offline model preview, not world screenshot.
 from PIL import Image,ImageDraw,ImageFont
 im=Image.new('RGB',(1100,600),'#172832');dr=ImageDraw.Draw(im);font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
 dr.text((40,27),'COMPACT INVENTORY  /  v2.8.1',font=font(31),fill='#e8f1eb')
 dr.text((40,84),'Actual saved model dimensions • collision-free display components',font=font(19),fill='#9eb8c1')
 colors={'dark_oak_planks':(91,65,41),'spruce_planks':(146,105,66),'birch_planks':(202,177,123),'jungle_planks':(160,115,74),'bookshelf':(154,108,58),'white_terracotta':(224,201,187),'azalea_leaves':(73,119,63),'smooth_quartz':(227,228,219),'terracotta':(172,113,88)}
 for i,mode in enumerate(('wall','cabinet')):
  ox=280+520*i;oy=460;sc=220
  def proj(x,y,z):return(ox+(x-z)*sc,oy+(x+z)*sc*.36-y*sc*.8)
  for n,pos,size in parts(1,mode):
   x,y,z=pos;w,h,k=size;c=colors[n];top=[proj(x,y+h,z),proj(x+w,y+h,z),proj(x+w,y+h,z+k),proj(x,y+h,z+k)]
   dr.polygon([top[1],proj(x+w,y,z),proj(x+w,y,z+k),top[2]],fill=tuple(int(a*.75) for a in c));dr.polygon([top[2],proj(x+w,y,z+k),proj(x,y,z+k),top[3]],fill=tuple(int(a*.85) for a in c));dr.polygon(top,fill=c)
  dr.text((70+520*i,530),'Wall shelf' if mode=='wall' else 'Slim cabinet',font=font(23),fill='#dcf1db')
 dst=overlay/'previews/Aracaju_v2.8.1_compact_inventory.png';dst.parent.mkdir(exist_ok=True);im.save(dst)
def package(base,work):
 overlay=work/'overlay';out=work/OUT
 shutil.rmtree(work/'source',ignore_errors=True)
 files=[p.relative_to(overlay).as_posix() for p in sorted(overlay.rglob('*')) if p.is_file()]
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*files],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()}
  assert old.keys()<=new.keys();unchanged=0;terrain=0
  for name,i in old.items():
   if name not in files:assert(i.CRC,i.file_size)==(new[name].CRC,new[name].file_size);unchanged+=1
   if '/region/' in name and name.endswith('.mca'):assert name not in files;terrain+=1
  assert terrain==1432
  for n in files:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain};assert report['bytes']<2_000_000_000
 write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 mode,base,work=sys.argv[1:];globals()[mode](Path(base),Path(work))
