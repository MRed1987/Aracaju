"""Append verified landscape models and air-only vanilla planting; preserve all prior block states and entities."""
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
def save_plants(chunk,ls):
 # These small plants affect WORLD_SURFACE only, not MOTION_BLOCKING/OCEAN_FLOOR.
 for sec in chunk.sections.values():sec.save()
 chunk.d['isLightOn']=T(1,0)
 maps=get(chunk.d,'Heightmaps',{})
 for k,(t,raw) in list(maps.items()):
  if k not in ('WORLD_SURFACE','WORLD_SURFACE_WG'):continue
  bits=12 if len(raw)==416 else next((b for b in range(9,14) if len(raw)==8*math.ceil(256/(64//b))),None)
  assert bits is not None
  a=unpack_longs(raw,bits,256)
  for r in ls:
   x,y,z=r['x'],r['y'],r['z'];top=chunk.top(x,z)[0];assert top==y
   a[(z%16)*16+x%16]=max(0,top+1-int(get(chunk.d,'yPos',-127))*16)
  maps[k]=T(12,pack_longs(a,bits))
 return encode(chunk.name,chunk.d)

def make(base,work):
 assert sha(base)==BASE_SHA
 root=work/'overlay'/PREFIX;root.mkdir(parents=True,exist_ok=True);overlay=work/'overlay';archive=zipfile.ZipFile(base);names=set(archive.namelist());world=Saved(archive,work/'partial')
 lib=Library(work/'resource_additions');records=json.loads((work/'landscape_placements.json').read_text());report=json.loads((work/'planning_report.json').read_text())
 protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 groups=collections.defaultdict(list);counts=collections.Counter();uids=set();actual=[];rejected=collections.Counter()
 # All support cells/old wall blocks are independently checked in the exact ZIP.
 for r in sorted(records,key=lambda r:(math.floor(r['pos'][0]/512),math.floor(r['pos'][2]/512),r['id'])):
  x,y,zz=r['pos'];cx,cz=math.floor(x/16),math.floor(zz/16)
  if (cx,cz) in protected:rejected['protected_anchor']+=1;continue
  if any((a//16,c//16) in protected or world.get(a,b,c)!=block for a,b,c,block in r['support_cells']):rejected['support_mismatch']+=1;continue
  # Independent full model-volume verification, not only the recorded anchor.
  cells=volumes(r['model'],r['pos'],r['yaw'],r['scale'])
  if cells!={tuple(v[:3]) for v in r['air_cells']} or any((a//16,c//16) in protected or world.get(a,b,c)!=block or (block not in PLAIN and not(r['allow_water'] and block=='water' and b<y)) for a,b,c,block in r['air_cells']):rejected['volume_mismatch']+=1;continue
  kind=r['kind'];model=r['model'];assert model in lib.geo
  uid=uuid.uuid5(uuid.NAMESPACE_URL,f'aracaju-v35/{r["id"]}/{x}/{y}/{zz}/{model}');assert uid not in uids;uids.add(uid)
  tags=['aracaju_v35','landscape35_object','landscape35_'+kind]
  p=list(map(float,r['pos']));size=2*r.get('radius',1.)+.4
  e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,tags)),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.3 if kind.startswith(('court_','sport_equipment_')) else 1.0),'width':T(5,float(size)),'height':T(5,float(max(1.,r.get('height',2.)))),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:landscape35_'+model)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,r['scale'])),'left_rotation':T(9,(5,r['quat'])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  groups[cx,cz].append(e);r.update({'uuid':str(uid),'model':model,'parts':len(lib.geo[model]['parts'])});actual.append(r);counts[kind]+=1
 assert len(actual)>=150 and not rejected,(len(actual),rejected)
 # Resource pack merge, preserving every old file entry by CRC/size.
 res=root/'resources.zip';res.write_bytes(archive.read(PREFIX+'resources.zip'))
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
 # Independent terrain verification and real air-only vegetation additions.
 plantings=json.loads((work/'landscape_plantings.json').read_text())
 occupied={tuple(v[:3]) for r in actual for v in r['air_cells']}
 plants_by=collections.defaultdict(list);plant_cells=set()
 for r in plantings:
  x,y,z=r['x'],r['y'],r['z'];key=(x,y,z)
  assert (x//16,z//16) not in protected and key not in occupied and key not in plant_cells
  assert r['old'] in ('air','cave_air') and r['new'] in PLANTS
  assert world.get(x,y,z)==r['old'] and world.get(x,y-1,z)==r['support']
  assert (r['support'] in ('sand','red_sand') and r['new']=='dead_bush') or (r['support'] in GREEN and r['new']!='dead_bush')
  plant_cells.add(key);plants_by[x//16,z//16].append(r)
 updates=collections.defaultdict(dict);plant_types=collections.Counter();verified_untouched_voxels=0
 for (cx,cz),ls in sorted(plants_by.items(),key=lambda i:(i[0][0]//32,i[0][1]//32,i[0])):
  src=world.region(cx,cz,'region');raw=read_region_chunk(src,cx,cz);assert raw
  before=Chunk(raw);after=Chunk(raw);expected={}
  for r in ls:
   x,y,z=r['x'],r['y'],r['z'];assert y//16 in after.sections and after.get(x,y,z)==r['old']
   after.set(x,y,z,r['new']);expected[(y//16,y%16,z%16,x%16)]=r['new'];plant_types[r['new']]+=1
  data=save_plants(after,ls);verify=Chunk(data)
  assert before.sections.keys()==verify.sections.keys()
  for sy,oldsec in before.sections.items():
   newsec=verify.sections[sy]
   if not any(k[0]==sy for k in expected):
    assert oldsec.d==newsec.d
    continue
   # Compare every original block-state record, including all properties.
   keys={v:i for i,v in enumerate(dict.fromkeys([val(10,v) for v in oldsec.palette+newsec.palette]))}
   a=np.array([keys[val(10,v)] for v in oldsec.palette])[oldsec.decode()]
   b=np.array([keys[val(10,v)] for v in newsec.palette])[newsec.decode()]
   diff={tuple(map(int,p)) for p in np.argwhere(a!=b)}
   want={k[1:] for k in expected if k[0]==sy};assert diff==want,(cx,cz,sy,diff,want)
   for yy,zz,xx in diff:
    assert newsec.names[newsec.decode()[yy,zz,xx]]==expected[sy,yy,zz,xx]
   verified_untouched_voxels+=4096-len(diff)
   for k in set(oldsec.d)|set(newsec.d):
    if k not in ('block_states','BlockLight','SkyLight'):assert oldsec.d.get(k)==newsec.d.get(k)
  for k in set(before.d)|set(verify.d):
   if k not in ('sections','Heightmaps','isLightOn'):assert before.d.get(k)==verify.d.get(k)
  updates[cx//32,cz//32][cx%32+32*(cz%32)]=data
 terrain_untouched_chunks=0
 for (rx,rz),up in updates.items():
  src=world.region(rx*32,rz*32,'region');dst=root/'region'/src.name;oldraw=rawchunks(src)
  rewrite_region(src,up,dst);newraw=rawchunks(dst)
  for i,v in oldraw.items():
   if i not in up:assert newraw[i]==v;terrain_untouched_chunks+=1
  for i,d in up.items():assert read_region_chunk(dst,rx*32+i%32,rz*32+i//32)==d
 # Player-selectable named public landscape and activity destinations.
 pack=root/'datapacks/aracaju_landscape';F=pack/'data/natureza/function'
 put(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 3.5 | Tropical landscape'}})
 for k in ('load','tick'):put(pack/f'data/minecraft/tags/function/{k}.json',{'values':['natureza:'+k]})
 put(F/'install.mcfunction','scoreboard objectives add nature35_menu trigger\nscoreboard objectives add nature35_goto trigger\ndata modify storage natureza:meta installed set value 1b\n')
 put(F/'load.mcfunction','execute unless data storage natureza:meta installed run function natureza:install\n')
 put(F/'tick.mcfunction','scoreboard players enable @a nature35_menu\nscoreboard players enable @a nature35_goto\nexecute as @a[scores={nature35_menu=1..}] run function natureza:tour\nexecute as @a[scores={nature35_goto=1..}] run function natureza:goto\n')
 samples=[]
 for k in sorted(counts):
  rr=next((r for r in actual if r['kind']==k),None)
  if rr:samples.append(rr)
 menu=[{'text':'ARACAJU — NATUREZA E LAZER 3.5\n','color':'gold','bold':True}];goto=[];tour=[];seen=set()
 for r in sorted(actual,key=lambda r:(not bool(r['site_name']),r['site_name'],r['kind'])):
  if len(tour)>=80:break
  name=r['site_name'] or r['kind'].replace('_',' ').title();key=name if r['site_name'] else r['kind']
  if key in seen or 'arrival' not in r:continue
  x,y,zz=r['arrival'];a,b,c=map(math.floor,(x,y,zz))
  if (a,b,c) in plant_cells or (a,b+1,c) in plant_cells or world.get(a,b,c) not in PLAIN or world.get(a,b+1,c) not in PLAIN or world.get(a,b-1,c) not in SITE:continue
  seen.add(key);i=len(tour)+1;tour.append(r)
  menu.append({'text':name+' — visita\n','color':'green','clickEvent':{'action':'run_command','value':f'/trigger nature35_goto set {i}'}})
  X,Y,Z=r['pos'];yaw=math.degrees(math.atan2(-(X-x),Z-zz));goto.append(f'execute if score @s nature35_goto matches {i} run tp @s {x} {y} {zz} {yaw:.2f} 0')
 put(F/'tour.mcfunction','scoreboard players set @s nature35_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n')
 put(F/'goto.mcfunction','\n'.join(goto+['scoreboard players set @s nature35_goto 0'])+'\n')
 path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=archive.read(PREFIX+path).decode();prefix,body=txt.split('tellraw @s ',1);m=json.loads(body);m.insert(2,{'text':'Natureza e Lazer / Tropical Landscape v3.5\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger nature35_menu'}});put(root/path,prefix+'tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
 n,d=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Tropical Landscape v3.5.0');packs=listv(get(a,'DataPacks'),'Enabled');assert 'file/aracaju_neighborhoods' in packs;packs.append('file/aracaju_landscape');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 stats=dict(counts)
 stats.update({'actual_displays':len(actual),'real_plant_blocks':len(plantings),'real_plant_types':dict(plant_types),'verified_existing_voxels_in_edited_sections_unchanged':verified_untouched_voxels,'edited_terrain_chunks':len(plants_by),'edited_terrain_regions':len(updates),'untouched_terrain_regions':1432-len(updates),'untouched_chunk_streams_in_edited_terrain_regions':terrain_untouched_chunks,'original_entities_preserved_in_modified_chunks':oldentities,'original_entity_chunks_byte_preserved':preserved_chunks,'modified_existing_entity_chunks':oldmodifiedchunks,'changed_entity_regions':len(regs),'tour_destinations':len(tour),'resource_model_variants':len(lib.geo),'rendered_cuboid_parts':sum(r['parts'] for r in actual),'verified_model_volume_cells':sum(len(r['air_cells']) for r in actual),'matched_sports_courts':sum(v for k,v in counts.items() if k.startswith('court_')),'sports_equipment_displays':sum(v for k,v in counts.items() if k.startswith('sport_equipment_')),'sports_sites_enhanced':len({(r['source_type'],r['source_id']) for r in actual if r['kind'].startswith(('court_','sport_equipment_'))}),'distinct_source_sites':report['distinct_source_sites']})
 plant_samples=[next(r for r in plantings if r['new']==k) for k in sorted(plant_types)]
 report.update({'verified_stats':stats,'independent_rejections':dict(rejected),'test_samples':samples,'plant_test_samples':plant_samples,'tour_destinations':[{'site':r['site_name'] or r['kind'],'arrival':r['arrival']} for r in tour],'limitations':['Actual public OSM footprints and matching saved terrain. Plant species, vegetation density, equipment and sports court line layouts are inferred, not surveyed or copied from photographs.','All live vegetation additions replace only existing air or cave_air; no previous solid blocks, water or prior entity records are removed or replaced. Native plant blocks can be interacted with in vanilla Minecraft; model objects are decorative and non-colliding.','Protected landmarks, existing traffic routes and mapped paths are excluded from new vegetation. Source water depth is kept; shallow mangroves are decorative roots only. No Minecraft client visual test or FPS benchmark.']})
 write(work/'landscape_validation.json',report);write(overlay/'landscape_validation.json',report);write(overlay/'Landscape_placement_plan.json',actual);write(overlay/'Landscape_real_plantings.json',plantings);shutil.copyfile(work/'osm_landscape.json',overlay/'osm_landscape.json')
 previews(overlay/'previews',world,lib.geo,actual,samples,plantings)
 print('LANDSCAPE BUILD VERIFIED',json.dumps(stats),flush=True)
def package(base,work):
 overlay=work/'overlay';out=work/OUT
 assert json.loads((work/'server_test_results.json').read_text())['success']
 names=[f.relative_to(overlay).as_posix() for f in overlay.rglob('*') if f.is_file()]
 expected_regions=json.loads((work/'landscape_validation.json').read_text())['verified_stats']['edited_terrain_regions']
 assert sum(n.startswith(PREFIX+'region/') and n.endswith('.mca') for n in names)==expected_regions
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*names],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()};assert old.keys()<=new.keys()
  unchanged=terrain=edited=0
  for n,i in old.items():
   if n not in names:assert (i.CRC,i.file_size)==(new[n].CRC,new[n].file_size),n;unchanged+=1
   if n.startswith(PREFIX+'region/') and n.endswith('.mca'):
    terrain+=1;edited+=int(n in names)
  assert terrain==1432 and edited==expected_regions
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain-edited,'edited_terrain_regions':edited,'all_prior_non_air_blocks_preserved':True,'previous_resource_entries_preserved':True}
 assert report['bytes']<2_000_000_000;write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
