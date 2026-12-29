"""Append verified residential detailing while preserving all previous terrain and entities."""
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
 root=work/'overlay'/PREFIX;root.mkdir(parents=True,exist_ok=True);overlay=work/'overlay';z=zipfile.ZipFile(base);names=set(z.namelist());world=Saved(z,work/'partial')
 lib=Library(work/'resource_additions');records=json.loads((work/'neighborhood_placements.json').read_text());report=json.loads((work/'planning_report.json').read_text())
 protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 groups=collections.defaultdict(list);counts=collections.Counter();uids=set();actual=[];rejected=collections.Counter()
 # All support cells/old wall blocks are independently checked in the exact ZIP.
 for r in sorted(records,key=lambda r:(math.floor(r['pos'][0]/512),math.floor(r['pos'][2]/512),r['id'])):
  x,y,zz=r['pos'];cx,cz=math.floor(x/16),math.floor(zz/16)
  if (cx,cz) in protected:rejected['protected_anchor']+=1;continue
  if any((a//16,c//16) in protected or world.get(a,b,c)!=block for a,b,c,block in r['support_cells']):rejected['support_mismatch']+=1;continue
  # Independent full model-volume verification, not only the recorded anchor.
  cells=volumes(r['model'],r['pos'],r['yaw'])
  if cells!={tuple(v[:3]) for v in r['air_cells']} or any((a//16,c//16) in protected or world.get(a,b,c)!=block or block not in PLAIN for a,b,c,block in r['air_cells']):rejected['volume_mismatch']+=1;continue
  kind=r['kind'];model=r['model'];assert model in lib.geo
  uid=uuid.uuid5(uuid.NAMESPACE_URL,f'aracaju-v34/{r["id"]}/{x}/{y}/{zz}/{model}');assert uid not in uids;uids.add(uid)
  tags=['aracaju_v34','neighborhood34_object','neighborhood34_'+kind]
  p=list(map(float,r['pos']));size=2*r.get('radius',1.)+.4
  e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,tags)),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,0.85),'width':T(5,float(size)),'height':T(5,float(max(1.,r.get('height',2.)))),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:neighborhood34_'+model)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,r['scale'])),'left_rotation':T(9,(5,r['quat'])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  groups[cx,cz].append(e);r.update({'uuid':str(uid),'model':model,'parts':len(lib.geo[model]['parts'])});actual.append(r);counts[kind]+=1
 assert len(actual)>=200 and not rejected,(len(actual),rejected)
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
 # New optional district exploration menu. Static details require no repeating model commands.
 pack=root/'datapacks/aracaju_neighborhoods';F=pack/'data/bairros/function'
 put(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 3.4 | Neighborhood character'}})
 for k in ('load','tick'):put(pack/f'data/minecraft/tags/function/{k}.json',{'values':['bairros:'+k]})
 put(F/'install.mcfunction','scoreboard objectives add district34_menu trigger\nscoreboard objectives add district34_goto trigger\ndata modify storage bairros:meta installed set value 1b\n')
 put(F/'load.mcfunction','execute unless data storage bairros:meta installed run function bairros:install\n')
 put(F/'tick.mcfunction','scoreboard players enable @a district34_menu\nscoreboard players enable @a district34_goto\nexecute as @a[scores={district34_menu=1..}] run function bairros:tour\nexecute as @a[scores={district34_goto=1..}] run function bairros:goto\n')
 samples=[]
 for k in sorted(counts):
  rr=next((r for r in actual if r['kind']==k),None)
  if rr:samples.append(rr)
 menu=[{'text':'ARACAJU — BAIRROS E CASAS 3.4\n','color':'gold','bold':True}];goto=[];tour=[];seen=set()
 for r in sorted(actual,key=lambda r:(r['district_nearest'],r['kind'] not in ('front_garden','facade_masonry','window_trim'))):
  district=r['district_nearest']
  if district=='Unlabelled' or district in seen or 'arrival' not in r:continue
  x,y,zz=r['arrival'];a,b,c=map(math.floor,(x,y,zz))
  if world.get(a,b,c) not in PLAIN or world.get(a,b+1,c) not in PLAIN or world.get(a,b-1,c) not in SITE:continue
  seen.add(district);i=len(tour)+1;tour.append(r)
  menu.append({'text':district+' — visita\n','color':'aqua','clickEvent':{'action':'run_command','value':f'/trigger district34_goto set {i}'}})
  X,Y,Z=r['pos'];yaw=math.degrees(math.atan2(-(X-x),Z-zz));goto.append(f'execute if score @s district34_goto matches {i} run tp @s {x} {y} {zz} {yaw:.2f} 0')
 put(F/'tour.mcfunction','scoreboard players set @s district34_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n')
 put(F/'goto.mcfunction','\n'.join(goto+['scoreboard players set @s district34_goto 0'])+'\n')
 path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=z.read(PREFIX+path).decode();prefix,body=txt.split('tellraw @s ',1);m=json.loads(body);m.insert(2,{'text':'Bairros e Casas / Neighborhood Character v3.4\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger district34_menu'}});put(root/path,prefix+'tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Neighborhood Character v3.4.0');packs=listv(get(a,'DataPacks'),'Enabled');assert 'file/aracaju_streets' in packs;packs.append('file/aracaju_neighborhoods');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 stats=dict(counts)
 stats.update({'actual_displays':len(actual),'enhanced_building_ways':len({r['source_id'] for r in actual if 'source_area_m2' in r}),'explicit_residential_buildings':len({r['source_id'] for r in actual if r['evidence'].startswith('explicit_residential')}),'context_inferred_residential_buildings':len({r['source_id'] for r in actual if r['evidence'].startswith('residential_landuse_inference')}),'named_locality_groups':len({r['district_nearest'] for r in actual}-{'Unlabelled'}),'original_terrain_regions_unchanged':1432,'original_entities_preserved_in_modified_chunks':oldentities,'original_entity_chunks_byte_preserved':preserved_chunks,'modified_existing_entity_chunks':oldmodifiedchunks,'changed_entity_regions':len(regs),'tour_destinations':len(tour),'resource_model_variants':len(lib.geo),'rendered_cuboid_parts':sum(r['parts'] for r in actual),'verified_clear_cells':sum(len(r['air_cells']) for r in actual)})
 report.update({'verified_stats':stats,'independent_rejections':dict(rejected),'test_samples':samples,'tour_destinations':[{'district':r['district_nearest'],'arrival':r['arrival']} for r in tour],'limitations':['Actual public OSM footprints and matching saved roof/wall blocks; exterior styling is inferred and not based on site surveys or private photos. Generic building outlines in mapped residential landuse are a context inference, not a confirmed dwelling.','Balconies are non-colliding decorative models adjacent to verified existing double-glass openings; they are not walkable. All new details are non-colliding displays. Actual terrain blocks and previous entities preserved.','Mapped barrier segments, gate posts and gardens are added only in verified open locations; not every mapped feature is modified. District labels use nearest named mapped locality rather than administrative borders.','No Minecraft client visual test or FPS benchmark.']})
 write(work/'neighborhood_validation.json',report);write(overlay/'neighborhood_validation.json',report);write(overlay/'Neighborhood_placement_plan.json',actual);shutil.copyfile(work/'osm_neighborhoods.json',overlay/'osm_neighborhoods.json')
 previews(overlay/'previews',world,lib.geo,actual,samples)
 print('NEIGHBORHOOD BUILD VERIFIED',json.dumps(stats),flush=True)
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
