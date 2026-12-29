"""Append original vanilla furniture displays to independently checked rooms."""
from prepare import *
from models import save,COLORS
import io,uuid,gzip,subprocess
from preview import previews
OUT='Aracaju_Authentic_Interiors_v3.2.0.zip'
DX=(1,0,-1,0); DZ=(0,1,0,-1);PLAIN=AIR-{'light'}
def floor(b):
 return ('_concrete' in b and '_powder' not in b or '_terracotta' in b or 'stone_bricks' in b or '_planks' in b or 'polished_' in b and '_slab' not in b and '_stairs' not in b or b in {'terracotta','smooth_stone','quartz_block','smooth_quartz','bricks','mud_bricks','smooth_sandstone','sandstone','andesite','diorite','granite','deepslate_tiles'})
def opaque(b):return floor(b) or '_wool' in b or b in {'iron_block','calcite','stone','cobblestone'}
def ceiling(b):return floor(b) or any(t in b for t in ('_slab','_stairs','_glass','_wool')) or b in {'glass','iron_block'}
def door(b):return any(t in b for t in ('_door','_gate','ladder'))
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
 root=work/'overlay'/PREFIX;root.mkdir(parents=True,exist_ok=True);overlay=work/'overlay'
 geo=save(work/'resource_additions');z=zipfile.ZipFile(base);names=set(z.namelist());world=Saved(z,work)
 one=json.loads(z.read(PREFIX+'arnis_one_world.json'))
 matched={r['id']:r for r in json.loads((work/'matched_buildings.json').read_text())}
 polygons={k:Polygon([project(one,lat,lon) for lon,lat in v['coordinates']]).buffer(-.15) for k,v in matched.items()}
 protected={tuple(map(int,l.split())) for l in (work/'protected_chunks.txt').read_text().splitlines()}
 rows=[l.split() for l in (work/'scan/placements.tsv').read_text().splitlines() if l.strip()]
 rows.sort(key=lambda t:(int(t[0])//512,int(t[2])//512,int(t[0]),int(t[2]),int(t[1]),int(t[3])))
 log=(work/'scan.log').read_text().splitlines()[-1];scan={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',log)};assert scan['errors']==0 and scan['placements']==len(rows)
 used=set();records=[];groups=collections.defaultdict(list);count=collections.Counter();reject=collections.Counter()
 for row in rows:
  x,y,zz,d,span,bid,kind,area,vx,vz=map(int,row[:10]);model=row[10];b=matched[bid];e=(d+1)%4
  assert model in geo and geo[model]['span']==span and b['category']==TYPES[kind] and 0<=d<4
  assert y-1>=b['ground_y']-1 and (b['scope']!='ground' or y-1<=b['ground_y']+3)
  cells=[(x+DX[e]*i,y,zz+DZ[e]*i) for i in range(span)]
  try:
   if any(c in used or (a//16,c3//16) in protected or not polygons[bid].contains(Point(a+.5,c3+.5)) for c in cells for a,_,c3 in [c]):reject['source_or_overlap']+=1;continue
   if any(world.get(a,y,c) not in PLAIN or world.get(a,y+1,c) not in PLAIN or not floor(world.get(a,y-1,c)) for a,_,c in cells):reject['clearance_or_floor']+=1;continue
   if any(not opaque(world.get(a+DX[d],y+i,c+DZ[d])) for a,_,c in cells for i in (0,1)):reject['wall']+=1;continue
   if any(door(world.get(a+i,y+h,c+j)) for a,_,c in cells for i in range(-2,3) for j in range(-2,3) if abs(i)+abs(j)<=2 for h in (0,1)):reject['near_door']+=1;continue
   if any(not any(ceiling(world.get(a,y+h,c)) for h in range(2,10)) for a,_,c in cells):reject['ceiling']+=1;continue
  except ValueError:reject['missing_chunk']+=1;continue
  p=[x+.5+DX[e]*(span-1)/2,y+0.,zz+.5+DZ[e]*(span-1)/2];theta=math.radians([90,0,-90,180][d]);uid=uuid.uuid5(uuid.NAMESPACE_URL,f'aracaju-v32/{x}/{y}/{zz}/{d}/{model}')
  ent={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v32','interior32_furniture','interior32_type_'+b['category']])),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,.75),'width':T(5,2.4),'height':T(5,2.1),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:interior32_'+model)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[4.,4.,4.])),'left_rotation':T(9,(5,[0.,math.sin(theta/2),0.,math.cos(theta/2)])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  k=math.floor(p[0]/16),math.floor(p[2]/16);assert k not in protected;groups[k].append(ent);used.update(cells)
  records.append({'uuid':str(uid),'model':model,'pos':p,'d':d,'cells':cells,'building_id':bid,'category':b['category'],'visitor_candidate':[vx,y,vz],'room_cells':area,'floor':world.get(x,y-1,zz),'parts':len(geo[model]['parts'])})
  count[b['category']]+=1
 assert len(records)>=50 and len(count)>=2,('insufficient verified interiors',len(records),dict(reject))
 assert len({r['uuid'] for r in records})==len(records)
 for r in records:
  x,y,zz=r['visitor_candidate']
  if (x,y,zz) not in used and world.get(x,y,zz) in PLAIN and world.get(x,y+1,zz) in PLAIN and floor(world.get(x,y-1,zz)):
   r['arrival']=[x+.5,y,zz+.5]
 samples=[]
 for kind in TYPES[1:]:
  eligible=[r for r in records if r['category']==kind and 'arrival' in r]
  eligible.sort(key=lambda r:(len(r['cells'])!=2,-r['room_cells'],r['building_id']))
  if eligible:samples.append(eligible[0])
 assert len(samples)>=2
 # Exact existing resource entries unchanged; new namespaces add no old overrides.
 res=root/'resources.zip';res.write_bytes(z.read(PREFIX+'resources.zip'))
 with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as a:
  old={x.filename:(x.CRC,x.file_size) for x in a.infolist()}
  for f in sorted((work/'resource_additions').rglob('*')):
   if f.is_file():
    n=f.relative_to(work/'resource_additions').as_posix();assert n not in old;a.write(f,n)
 with zipfile.ZipFile(res) as a:
  assert a.testzip() is None
  assert all((a.getinfo(n).CRC,a.getinfo(n).file_size)==v for n,v in old.items())
 # Add only to previously absent entity chunks.
 regs=collections.defaultdict(dict)
 for (cx,cz),ls in groups.items():
  data=encode('',{'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,ls))})
  assert len(listv(Reader(data).root()[1],'Entities'))==len(ls)
  regs[cx//32,cz//32][cx%32+32*(cz%32)]=data
 preserved=0
 for (rx,rz),up in regs.items():
  n=f'r.{rx}.{rz}.mca';src=work/'entity_base'/n;src.parent.mkdir(exist_ok=True)
  if PREFIX+'entities/'+n in names:src.write_bytes(z.read(PREFIX+'entities/'+n))
  oldraw=rawchunks(src);assert not set(oldraw)&set(up)
  dst=root/'entities'/n;rewrite_region(src,up,dst);newraw=rawchunks(dst)
  assert all(newraw[i]==v for i,v in oldraw.items());preserved+=len(oldraw)
  for i,data in up.items():assert read_region_chunk(dst,rx*32+i%32,rz*32+i//32)==data
 # Opt-in teleport menu with independently checked clear standing points.
 pack=root/'datapacks/aracaju_interiors';F=pack/'data/interiores/function'
 put(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 3.2 | Interior visits'}})
 for k in ('load','tick'):put(pack/f'data/minecraft/tags/function/{k}.json',{'values':['interiores:'+k]})
 put(F/'load.mcfunction','execute unless data storage interiores:meta installed run function interiores:install\n')
 put(F/'install.mcfunction','scoreboard objectives add interior_menu trigger\nscoreboard objectives add interior_goto trigger\ndata modify storage interiores:meta installed set value 1b\n')
 put(F/'tick.mcfunction','scoreboard players enable @a interior_menu\nscoreboard players enable @a interior_goto\nexecute as @a[scores={interior_menu=1..}] run function interiores:tour\nexecute as @a[scores={interior_goto=1..}] run function interiores:goto\n')
 menu=[{'text':'ARACAJU — INTERIORES 3.2\n','color':'gold','bold':True}];goto=[]
 labels=['','Moradia','Hotel','Restaurante','Loja','Mercado','Vestuário','Escritório','Escola','Saúde','Igreja','Esporte','Oficina','Serviço público','Biblioteca']
 for i,r in enumerate(samples,1):
  x,y,zz=r['arrival'];a,b,c=r['pos'];yaw=math.degrees(math.atan2(-(a-x),c-zz))
  label=labels[TYPES.index(r['category'])]
  if r['category']!='residential' and matched[r['building_id']]['name']:label+=' — '+matched[r['building_id']]['name']
  menu.append({'text':label+'\n','color':'aqua','clickEvent':{'action':'run_command','value':f'/trigger interior_goto set {i}'}})
  goto.append(f'execute if score @s interior_goto matches {i} run tp @s {x} {y} {zz} {yaw:.2f} 0')
 put(F/'tour.mcfunction','scoreboard players set @s interior_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n')
 put(F/'goto.mcfunction','\n'.join(goto+['scoreboard players set @s interior_goto 0'])+'\n')
 p='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=z.read(PREFIX+p).decode();prefix,body=txt.split('tellraw @s ',1);m=json.loads(body);m.insert(2,{'text':'Interiores / Interiors v3.2\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger interior_menu'}});put(root/p,prefix+'tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Authentic Interiors v3.2.0');packs=listv(get(a,'DataPacks'),'Enabled');assert 'file/aracaju_living' in packs;packs.append('file/aracaju_interiors');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 stats={'source_matched_buildings':len(matched),'buildings_actually_furnished':len({r['building_id'] for r in records}),'new_furniture_suites':len(records),'rendered_cuboid_parts':sum(r['parts'] for r in records),'distinct_models_used':len({r['model'] for r in records}),'distinct_building_categories':len(count),'tour_destinations':len(samples),'old_terrain_regions_unchanged':1432,'original_entity_chunks_byte_preserved_in_changed_regions':preserved,'new_entity_chunks':len(groups),'new_entity_regions':len(regs)}
 report={'stats':stats,'counts_by_category':dict(count),'planner':scan,'independent_rejections':dict(reject),'source_validation':json.loads((work/'source_validation.json').read_text()),'test_samples':samples,'limitations':['Building use inferred from public OSM tags and contained POIs; room functions and furniture arrangements are inferred, not surveyed.','Furniture visual-only, non-colliding display entities; existing vanilla furniture retained.','Protected landmark and occupied entity chunks excluded; untagged/ambiguous buildings not part of this pass.']}
 write(work/'interior_validation.json',report);write(overlay/'interior_validation.json',report);write(overlay/'Interior_placement_plan.json',records)
 for name in ('building_use_audit.csv','osm_interiors.json','osm_poi_buildings.json','source_validation.json'):shutil.copyfile(work/name,overlay/name)
 previews(overlay/'previews',world,geo,records,samples)
 print('INTERIOR BUILD VERIFIED',json.dumps(stats),dict(count),flush=True)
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
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3])
 (make if op=='build' else package)(b,w)
