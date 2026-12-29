"""Append verified original street displays; old terrain and entity data are retained."""
from planner import *
from models import Library,SCALE
from preview import previews
import uuid,gzip,subprocess,shutil
def put(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def rawchunks(p):
 if not p.exists():return {}
 raw=p.read_bytes();out={}
 for i,loc in enumerate(struct.unpack('>1024I',raw[:4096])):
  if loc:
   off=(loc>>8)*4096;n=struct.unpack_from('>I',raw,off)[0];out[i]=raw[off:off+4+n]
 return out
def make(base,work):
 assert sha(base)==BASE_SHA
 root=work/'overlay'/PREFIX;root.mkdir(parents=True,exist_ok=True);overlay=work/'overlay';z=zipfile.ZipFile(base);names=set(z.namelist());world=Terrain(z,work/'partial')
 lib=Library(work/'resource_additions');records=json.loads((work/'street_placements.json').read_text());report=json.loads((work/'planning_report.json').read_text())
 protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 groups=collections.defaultdict(list);counts=collections.Counter();uids=set();actual=[];rejected=collections.Counter()
 # All support cells/old wall blocks are independently checked in the exact ZIP.
 for r in sorted(records,key=lambda r:(math.floor(r['pos'][0]/512),math.floor(r['pos'][2]/512),r['id'])):
  x,y,zz=r['pos'];cx,cz=math.floor(x/16),math.floor(zz/16)
  if (cx,cz) in protected:rejected['protected_anchor']+=1;continue
  if any((a//16,c//16) in protected or world.get(a,b,c)!=block for a,b,c,block in r['support_cells']):rejected['support_mismatch']+=1;continue
  if any(world.get(a,b,c)!=block for a,b,c,block in r.get('wall_cells',[])):rejected['wall_mismatch']+=1;continue
  if any(world.get(a,b,c) not in PLAIN for a,b,c in r.get('front_cells',[])):rejected['front_mismatch']+=1;continue
  if r['kind'] not in ('utility_wire','business_sign','crosswalk_stripe','parking_line','curb_segments'):
   if any(world.get(a,b+h,c) not in AIR for a,b,c,_ in r['support_cells'] for h in range(1,math.ceil(r['height'])+1)):rejected['headroom_mismatch']+=1;continue
  if r['kind']=='utility_wire':
   if any(world.get(math.floor(a),math.floor(b),math.floor(c)) not in AIR for a,b,c in line_samples(*r['endpoints'],1)):rejected['wire_clearance']+=1;continue
  kind=r['kind'];model=r['model']
  if kind=='street_name':model=lib.sign(r['text'],'street')
  if kind=='business_sign':model=lib.sign(r['text'],'business')
  if kind=='stop_sign':model=lib.sign('PARE','stop')
  assert model in lib.geo,model
  uid=uuid.uuid5(uuid.NAMESPACE_URL,f'aracaju-v33/{r["id"]}/{x}/{y}/{zz}/{model}');assert uid not in uids;uids.add(uid)
  tags=['aracaju_v33','street33_object','street33_'+kind]
  if kind in ('mapped_lamp','inferred_lamp'):tags+=['street33_lamp']
  if kind=='traffic_signal':tags+=['street33_signal']
  p=list(map(float,r['pos']));size=2*r.get('radius',1.)+.4
  e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,tags)),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.0 if kind not in ('utility_wire','utility_tower','mapped_tree','inferred_waterfront_palm') else 1.6),'width':T(5,float(size)),'height':T(5,float(max(1.,r.get('height',2.)))),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:street33_'+model)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,r['scale'])),'left_rotation':T(9,(5,r['quat'])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  groups[cx,cz].append(e);r.update({'uuid':str(uid),'model':model,'parts':len(lib.geo[model]['parts'])});actual.append(r);counts[kind]+=1
 assert len(actual)>=100 and counts['street_name']>=10
 # Resource pack merge, preserving every old file entry by CRC/size.
 res=root/'resources.zip';res.write_bytes(z.read(PREFIX+'resources.zip'))
 with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as a:
  old={x.filename:(x.CRC,x.file_size) for x in a.infolist()}
  for f in sorted((work/'resource_additions').rglob('*')):
   if f.is_file():
    n=f.relative_to(work/'resource_additions').as_posix();assert n not in old;a.write(f,n)
 with zipfile.ZipFile(res) as a:
  assert a.testzip() is None and all((a.getinfo(n).CRC,a.getinfo(n).file_size)==v for n,v in old.items())
 # Merge old entity chunk records verbatim at NBT level; untouched chunk streams exact.
 regs=collections.defaultdict(dict);oldentities=0;oldmodifiedchunks=0
 for (cx,cz),ls in groups.items():
  rx,rz=cx//32,cz//32;n=f'r.{rx}.{rz}.mca';src=world.region(cx,cz,'entities');raw=read_region_chunk(src,cx,cz)
  if raw:
   name,d=Reader(raw).root();orig=list(listv(d,'Entities'));oldentities+=len(orig);oldmodifiedchunks+=1
  else:
   name='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))};orig=[]
  listv(d,'Entities').extend(ls);data=encode(name,d);check=listv(Reader(data).root()[1],'Entities')
  assert [val(10,v) for v in check[:len(orig)]]==[val(10,v) for v in orig] and [val(10,v) for v in check[len(orig):]]==[val(10,v) for v in ls]
  regs[rx,rz][cx%32+32*(cz%32)]=data
 preserved_chunks=0
 for (rx,rz),up in regs.items():
  src=world.region(rx*32,rz*32,'entities');dst=root/'entities'/src.name;oldraw=rawchunks(src)
  rewrite_region(src,up,dst);newraw=rawchunks(dst)
  for i,v in oldraw.items():
   if i not in up:assert newraw[i]==v;preserved_chunks+=1
  for i,d in up.items():assert read_region_chunk(dst,rx*32+i%32,rz*32+i//32)==d
 # Vanilla timed traffic signals and actual lights. Signals are decorative,
 # and intentionally are not used to control the old simulated road circuits.
 pack=root/'datapacks/aracaju_streets';F=pack/'data/ruas/function'
 put(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 3.3 | Streetscape, lights and visits'}})
 for k in ('load','tick'):put(pack/f'data/minecraft/tags/function/{k}.json',{'values':['ruas:'+k]})
 put(F/'install.mcfunction','scoreboard objectives add street33_meta dummy\nscoreboard objectives add street33_menu trigger\nscoreboard objectives add street33_goto trigger\nscoreboard players set #clock street33_meta 0\nscoreboard players set #phase street33_meta 0\ndata modify storage ruas:meta installed set value 1b\n')
 put(F/'load.mcfunction','execute unless data storage ruas:meta installed run function ruas:install\nscoreboard players set #clock street33_meta 0\nscoreboard players set #phase street33_meta 0\n')
 put(F/'tick.mcfunction','''scoreboard players enable @a street33_menu
scoreboard players enable @a street33_goto
execute as @a[scores={street33_menu=1..}] run function ruas:tour
execute as @a[scores={street33_goto=1..}] run function ruas:goto
scoreboard players add #clock street33_meta 1
execute if score #clock street33_meta matches 40.. run function ruas:pulse
''')
 put(F/'pulse.mcfunction','''scoreboard players set #clock street33_meta 0
scoreboard players add #phase street33_meta 1
execute if score #phase street33_meta matches 31.. run scoreboard players set #phase street33_meta 0
function ruas:signals
function ruas:lighting
''')
 put(F/'signals.mcfunction','\n'.join(f'execute if score #phase street33_meta matches {rg} as @e[type=minecraft:item_display,tag=street33_signal] run data modify entity @s item.components."minecraft:item_model" set value "aracaju:street33_signal_{color}"' for rg,color in [('0..13','red'),('14..27','green'),('28..30','amber')])+'\n')
 put(F/'lighting.mcfunction','''execute as @e[type=minecraft:item_display,tag=street33_lamp] at @s if block ~ ~4 ~ minecraft:air run setblock ~ ~4 ~ minecraft:light[level=15]
execute as @e[type=minecraft:item_display,tag=street33_lamp] at @s if block ~ ~4 ~ minecraft:cave_air run setblock ~ ~4 ~ minecraft:light[level=15]
''')
 # Select representative objects and independently check preview arrival points.
 samples=[]
 order=['street_name','business_sign','mapped_lamp','inferred_lamp','bus_shelter','bus_stop','traffic_signal','stop_sign','bench','waste_bin','bike_rack','mapped_tree','inferred_waterfront_palm','utility_tower','utility_pole','crosswalk_stripe','parking_line','curb_segments','utility_wire']
 for k in order:
  rr=next((r for r in actual if r['kind']==k),None)
  if rr:samples.append(rr)
 menu=[{'text':'ARACAJU — RUAS E PAISAGEM 3.3\n','color':'gold','bold':True}];goto=[];tour=[]
 for r in samples:
  if 'arrival' not in r:continue
  x,y,zz=r['arrival'];a,b,c=map(math.floor,(x,y,zz))
  if world.get(a,b,c) not in PLAIN or world.get(a,b+1,c) not in PLAIN or world.get(a,b-1,c) not in SITE:continue
  i=len(tour)+1;tour.append(r);name=r.get('text') or {'mapped_lamp':'Iluminação pública','inferred_lamp':'Iluminação de rua','bus_stop':'Parada de ônibus','bus_shelter':'Abrigo de ônibus','traffic_signal':'Semáforo','bench':'Banco de praça','waste_bin':'Lixeira','bike_rack':'Bicicletário','mapped_tree':'Árvore','inferred_waterfront_palm':'Coqueiro','utility_tower':'Torre elétrica','utility_pole':'Poste elétrico'}.get(r['kind'],r['kind'])
  menu.append({'text':name+'\n','color':'aqua','clickEvent':{'action':'run_command','value':f'/trigger street33_goto set {i}'}})
  X,Y,Z=r['pos'];yaw=math.degrees(math.atan2(-(X-x),Z-zz));goto.append(f'execute if score @s street33_goto matches {i} run tp @s {x} {y} {zz} {yaw:.2f} 0')
 put(F/'tour.mcfunction','scoreboard players set @s street33_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n')
 put(F/'goto.mcfunction','\n'.join(goto+['scoreboard players set @s street33_goto 0'])+'\n')
 path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=z.read(PREFIX+path).decode();prefix,body=txt.split('tellraw @s ',1);m=json.loads(body);m.insert(2,{'text':'Ruas e Paisagem / Streetscape v3.3\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger street33_menu'}});put(root/path,prefix+'tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Real Streetscape v3.3.0');packs=listv(get(a,'DataPacks'),'Enabled');assert 'file/aracaju_interiors' in packs;packs.append('file/aracaju_streets');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 stats=dict(counts)
 stats.update({'actual_displays':len(actual),'distinct_street_names':len({r['text'] for r in actual if r['kind']=='street_name'}),'distinct_business_names':len({r['text'] for r in actual if r['kind']=='business_sign'}),'mapped_marked_crossings':len({r['source_id'] for r in actual if r['kind']=='crosswalk_stripe'}),'parking_areas':len({r['source_id'] for r in actual if r['kind']=='parking_line'}),'curb_metres':sum(r['length_m'] for r in actual if r['kind']=='curb_segments'),'light_emitters':counts['mapped_lamp']+counts['inferred_lamp'],'original_terrain_regions_unchanged':1432,'original_entities_preserved_in_modified_chunks':oldentities,'original_entity_chunks_byte_preserved':preserved_chunks,'modified_existing_entity_chunks':oldmodifiedchunks,'changed_entity_regions':len(regs),'tour_destinations':len(tour),'resource_model_variants':len(lib.geo),'rendered_cuboid_parts':sum(r['parts'] for r in actual)})
 report.update({'verified_stats':stats,'independent_rejections':dict(rejected),'test_samples':samples,'limitations':['Explicit mapped point locations may move within documented fit tolerance; crossing stripes only where markings were explicitly mapped. Street sign posts and commercial panels are inferred placement and original typography, not surveyed or copied logos.','Tagged lit roads use inferred lamp spacing. Mapped utility supports use generic shapes, cables only checked clear spans between matched mapped supports.','Traffic lights cycle independently and do not control the pre-existing moving vehicles. New lamps emit vanilla invisible light blocks once loaded; no terrain files changed in the shipping archive.','New street furniture and curb/road stripes are decorative non-colliding item displays. No actual client visual or FPS test.']})
 write(work/'streetscape_validation.json',report);write(overlay/'streetscape_validation.json',report);write(overlay/'Streetscape_placement_plan.json',actual);shutil.copyfile(work/'osm_streetscape.json',overlay/'osm_streetscape.json')
 previews(overlay/'previews',world,lib.geo,actual,samples)
 print('STREETSCAPE BUILD VERIFIED',json.dumps(stats),flush=True)
def package(base,work):
 overlay=work/'overlay';out=work/OUT
 assert json.loads((work/'server_test_results.json').read_text())['success']
 names=[f.relative_to(overlay).as_posix() for f in overlay.rglob('*') if f.is_file()]
 assert not any(n.startswith(PREFIX+'region/') for n in names)
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*names],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()};assert old.keys()<=new.keys()
  unchanged=terrain=0
  for n,i in old.items():
   if n not in names:assert (i.CRC,i.file_size)==(new[n].CRC,new[n].file_size),n;unchanged+=1
   if n.startswith(PREFIX+'region/') and n.endswith('.mca'):assert n not in names;terrain+=1
  assert terrain==1432
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain,'previous_resource_entries_preserved':True}
 assert report['bytes']<2_000_000_000;write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
