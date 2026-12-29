"""Append individual Centro Histórico additions to the exact validated full world."""
from audit import *
from historic_plan import Site,generate,BOUNDS,COL,grid,AIR as MODEL_AIR,entity_box,structural,overlap
import uuid,gzip,shutil,random
from PIL import Image,ImageDraw
from shapely.geometry import shape
OUT='Aracaju_Centro_Historico_v3.7.0.zip'
SCALE=8.
def put(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def rawchunks(p):
 if not p.exists():return {}
 raw=p.read_bytes();out={}
 for i,loc in enumerate(struct.unpack('>1024I',raw[:4096])):
  if loc:
   off=(loc>>8)*4096;n=struct.unpack_from('>I',raw,off)[0];out[i]=raw[off:off+4+n]
 return out
PALETTE={'cream':(227,211,172),'ivory':(237,234,222),'white':(243,239,229),'stone':(181,177,168),'shade':(177,178,171),'dark':(71,44,28),'bronze':(91,130,113),'gold':(211,173,68),'blue':(55,99,144),'glass':(134,183,206),'amber':(225,172,78),'red':(171,81,56),'marble':(235,230,220),'gray':(68,73,76),'black':(34,36,37),'green':(78,108,75),'wood':(139,95,54),'linen':(233,221,195),'burgundy':(126,46,54),'slate':(66,72,78),'leaf':(79,125,65),'ochre':(205,153,79)}
class Library:
 def __init__(self,root):
  a=root/'assets/aracaju';self.tex=a/'textures/item';self.models=a/'models/item';self.items=a/'items'
  for p in (self.tex,self.models,self.items):p.mkdir(parents=True,exist_ok=True)
  for k,color in PALETTE.items():
   r=random.Random('historic37'+k);im=Image.new('RGB',(16,16));pixels=[]
   for y in range(16):
    for x in range(16):
     f=r.randint(-4,4)+(-7 if k in ('dark','wood') and y%5==0 else 0)
     pixels.append(tuple(max(0,min(255,i+f)) for i in color))
   im.putdata(pixels);im.save(self.tex/f'historic37_{k}.png')
 def store(self,r):
  name='historic37_'+r['id'];p=r['pos'];els=[];tex={}
  for a,b,col in r['parts']:
   lo=[round(8+16*(x-c)/SCALE,5) for x,c in zip(a,p)];hi=[round(8+16*(x-c)/SCALE,5) for x,c in zip(b,p)]
   assert all(-16<=x<y<=32 for x,y in zip(lo,hi)),(name,lo,hi)
   tex[col]='aracaju:item/historic37_'+col
   els.append({'from':lo,'to':hi,'faces':{f:{'texture':'#'+col,'uv':[0,0,16,16]} for f in ('north','south','east','west','up','down')}})
  put(self.models/(name+'.json'),{'ambientocclusion':False,'textures':tex,'elements':els});put(self.items/(name+'.json'),{'model':{'type':'minecraft:model','model':'aracaju:item/'+name}})
  return name
def palace(world,info):
 # Expand actual previous v1.2/v1.3 geometry from the square audit; not the conflicting POI.
 b=(5860,5946,-11018,-10955,-1582,-1548);v,n,e=extract(world,b)
 tags=[e0 for e0 in e if 'v12_palacio' in e0['tags'] or 'v13_palacio' in e0['tags']]
 assert len(tags)>=300,len(tags)
 p=np.array([i['pos'] for i in tags]);lo=p.min(0);hi=p.max(0)
 x0,x1=math.floor(lo[0])-1,math.ceil(hi[0])+2;z0,z1=math.floor(lo[2])-1,math.ceil(hi[2])+2
 assert 15<=x1-x0<=60 and 12<=z1-z0<=60,(lo,hi)
 # Lowest earlier model level and saved terrain around the existing model determine ground.
 heights=[world.surface(x,z)[0] for x in range(x0-3,x1+3,4) for z in (z0-2,z1+2)]
 h=[x for x in heights if -1590<x<-1565];g=int(collections.Counter(h).most_common(1)[0][0]) if h else -1575
 info={**info,'ground_y':g,'origin':[b[4],b[2],b[0]],'bounds':list(b),'previous_model_tag_count':len(tags),'previous_model_bounds':[x0,x1,z0,z1],'location_note':'Existing v1.2/v1.3 Palácio model is retained at its saved coordinates. OSM node does not coincide; not relocated.'}
 return Site('palacio',info,v,n,e,(x0,x1,z0,z1))
def sites(world,work):
 D=json.loads((work/'audit.json').read_text());out={}
 for k,i in D.items():
  if k=='palacio':out[k]=palace(world,i);continue
  # Re-read precisely the audited area from the exact base archive, including rooftop clearance.
  b=list(i['bounds'])
  if k=='salvador':b[5]=max(b[5],-1545)
  v,n,e=extract(world,b)
  if k!='salvador':
   data=np.load(work/(k+'.npz'));assert np.array_equal(v,data['v']) and list(n)==list(data['names']),k
  b0=BOUNDS.get(k,(b[0],b[1],b[2],b[3]))
  s=Site(k,i,v,n,e,b0);out[k]=s
 return out
def arrival(s,world):
 x0,x1,z0,z1=s.bounds;cx=(x0+x1)/2;cz=(z0+z1)/2
 if s.k=='fausto':cx,cz=s.info['point'];cand=[(cx+math.sin(t)*r,cz+math.cos(t)*r) for r in (12,18,30,35) for t in np.linspace(0,math.tau,24,endpoint=False)]
 else:
  side={'catedral':'E','palacio':'N','museu':'E','salvador':'S','alfandega':'W'}[s.k]
  cand=[]
  for d in (4,6,9,12):
   for j in (0,-3,3,-6,6):
    cand.append({'E':(x1+d,cz+j),'W':(x0-d,cz+j),'N':(cx+j,z0-d),'S':(cx+j,z1+d)}[side])
 for x,z in cand:
  X,Z=math.floor(x),math.floor(z)
  for y in range(s.g-2,s.g+5):
   b=world.get(X,y-1,Z)
   if b in ('grass_block','stone_bricks','polished_andesite','smooth_stone','polished_diorite','cobblestone','andesite','light_gray_concrete','cracked_stone_bricks','sandstone','granite_stairs','polished_granite_slab') and all(world.get(X,y+d,Z) in MODEL_AIR for d in (0,1,2)):
    if not any((X,y,Z) in s.newcells or (X,y+1,Z) in s.newcells for _ in (0,)):return [X+.5,y,Z+.5]
 return None
def make(base,work):
 assert sha(base)==BASE_SHA
 root=work/'overlay'/PREFIX;root.mkdir(parents=True,exist_ok=True);overlay=work/'overlay';z=zipfile.ZipFile(base);world=Saved(z,work/'partial')
 lib=Library(work/'resource_additions');allsite=sites(world,work);records=[];results={};tour=[]
 for k,s in allsite.items():
  rows=generate(s);assert len(rows)>=6,(k,s.rej)
  results[k]={'name':LABELS[k],'saved_model_bounds':list(s.bounds),'osm_source':{x:s.info.get(x) for x in ('osm_id','osm_type','point','actual_footprint','location_note','previous_model_tag_count')},'new_models':len(rows),'kinds':dict(collections.Counter(r['kind'] for r in rows)),'rejected_candidates':dict(s.rej),'cuboids':sum(len(r['parts']) for r in rows)}
  if (a:=arrival(s,world)):tour.append({'name':LABELS[k],'site':k,'arrival':a,'target':[float((s.bounds[0]+s.bounds[1])/2),float((s.bounds[2]+s.bounds[3])/2)]})
  records+=rows
 assert len(records)>=180 and len(tour)>=5,(len(records),tour)
 groups=collections.defaultdict(list);uids=set();actual=[]
 for r in records:
  x,y,zz=r['pos'];cx,cz=math.floor(x/16),math.floor(zz/16)
  # Independently re-read every occupied voxel and every original supporting block.
  cells={c for a,b,_ in r['parts'] for c in grid(a,b)};assert cells=={tuple(v[:3]) for v in r['air_cells']}
  r['air_cells']=[(*c,world.get(*c)) for c in sorted(cells)]
  assert all(q[3] in MODEL_AIR for q in r['air_cells']),(r['id'],'air',[q for q in r['air_cells'] if q[3] not in MODEL_AIR][:5])
  assert all(world.get(a,b,c)==block for a,b,c,block in r['support_cells']),(r['id'],'support')
  asset=lib.store(r);uid=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v37/'+r['id']);assert uid not in uids;uids.add(uid)
  p=list(map(float,r['pos']));radius=max(max(abs(a[i]-p[i]),abs(b[i]-p[i])) for a,b,_ in r['parts'] for i in range(3));size=max(2.,2*radius+.3)
  tags=['aracaju_v37','historic37_object','historic37_'+r['site'],'historic37_'+r['kind']]
  e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,tags)),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.3),'width':T(5,float(size)),'height':T(5,float(size)),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:'+asset)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[SCALE]*3)),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  groups[cx,cz].append(e);r.update(uuid=str(uid),asset_model=asset,scale=[SCALE]*3);actual.append(r)
 res=root/'resources.zip';res.write_bytes(z.read(PREFIX+'resources.zip'))
 with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as a:
  old={x.filename:(x.CRC,x.file_size) for x in a.infolist()}
  for f in sorted((work/'resource_additions').rglob('*')):
   if f.is_file():
    n=f.relative_to(work/'resource_additions').as_posix();assert n not in old;a.write(f,n)
 with zipfile.ZipFile(res) as a:assert a.testzip() is None and all((a.getinfo(n).CRC,a.getinfo(n).file_size)==v for n,v in old.items())
 regs=collections.defaultdict(dict);oldentities=oldmodifiedchunks=0
 for (cx,cz),ls in groups.items():
  rx,rz=cx//32,cz//32;src=world.region(cx,cz,'entities');raw=read_region_chunk(src,cx,cz)
  if raw:
   name,d=Reader(raw).root();orig=list(listv(d,'Entities'));oldentities+=len(orig);oldmodifiedchunks+=1
  else:name='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))};orig=[]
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
 pack=root/'datapacks/aracaju_centro_historico';F=pack/'data/centro/function'
 put(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 3.7 | Centro Histórico'}})
 for k in ('load','tick'):put(pack/f'data/minecraft/tags/function/{k}.json',{'values':['centro:'+k]})
 put(F/'install.mcfunction','scoreboard objectives add centro37_menu trigger\nscoreboard objectives add centro37_goto trigger\ndata modify storage centro:meta installed set value 1b\n')
 put(F/'load.mcfunction','execute unless data storage centro:meta installed run function centro:install\n')
 put(F/'tick.mcfunction','scoreboard players enable @a centro37_menu\nscoreboard players enable @a centro37_goto\nexecute as @a[scores={centro37_menu=1..}] run function centro:tour\nexecute as @a[scores={centro37_goto=1..}] run function centro:goto\n')
 menu=[{'text':'ARACAJU — CENTRO HISTÓRICO 3.7\n','color':'gold','bold':True}];goto=[]
 for i,r in enumerate(tour,1):
  x,y,zz=r['arrival'];X,Z=r['target'];yaw=math.degrees(math.atan2(-(X-x),Z-zz));goto.append(f'execute if score @s centro37_goto matches {i} run tp @s {x} {y} {zz} {yaw:.2f} 0')
  menu.append({'text':r['name']+'\n','color':'aqua','clickEvent':{'action':'run_command','value':f'/trigger centro37_goto set {i}'}})
 put(F/'tour.mcfunction','scoreboard players set @s centro37_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n');put(F/'goto.mcfunction','\n'.join(goto+['scoreboard players set @s centro37_goto 0'])+'\n')
 path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=z.read(PREFIX+path).decode();prefix,body=txt.split('tellraw @s ',1);m=json.loads(body);m.insert(2,{'text':'Centro Histórico v3.7\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger centro37_menu'}});put(root/path,prefix+'tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Centro Histórico v3.7.0');packs=listv(get(a,'DataPacks'),'Enabled');assert 'file/aracaju_public_landmarks' in packs;packs.append('file/aracaju_centro_historico');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 samples=[]
 for k in allsite:
  ls=[r for r in actual if r['site']==k];samples.append(max(ls,key=lambda r:len(r['parts'])))
  rr=next((r for r in ls if r['side']=='interior' and r not in samples),None)
  if rr:samples.append(rr)
 stats={'historic_sites_enhanced':len(results),'new_display_models':len(actual),'new_model_cuboid_parts':sum(len(r['parts']) for r in actual),'verified_clear_cells':sum(len(r['air_cells']) for r in actual),'original_terrain_regions_unchanged':1432,'original_entities_preserved_in_modified_chunks':oldentities,'original_entity_chunks_byte_preserved':preserved_chunks,'modified_existing_entity_chunks':oldmodifiedchunks,'changed_entity_regions':len(regs),'tour_destinations':len(tour)}
 report={'verified_stats':stats,'sites':results,'test_samples':samples,'tour_destinations':tour,'limitations':['Reference-based surface detail, not survey-grade reconstruction. São Salvador uses a mapped point and inferred saved shell, not a measured outline. Its bell tower is a decorative display, not a walkable structure.','The Palácio prior model and OSM point disagree. The existing tagged geometry is retained, no relocation attempted. The specific exterior is not a measured match.','The museum keeps the old v1.2/v1.3 geometry; new cases and church/library furnishings are original approximations of use, not exact room plans or exhibits.','No Minecraft client visual test or FPS benchmark; previews are offline reconstructions of saved geometry.']}
 put(work/'historic_validation.json',report);put(overlay/'historic_validation.json',report);put(work/'historic_placements.json',actual);put(overlay/'Historic_placement_plan.json',actual);shutil.copyfile(work/'historic_source.json',overlay/'osm_historic_reference.json');shutil.copyfile(P/'references.json',overlay/'Historic_architecture_references.json')
 from historic_preview import previews
 previews(overlay/'previews',allsite,actual)
 print('HISTORIC BUILD VERIFIED',json.dumps(stats),flush=True)
 for k,v in results.items():print(k,json.dumps(v,ensure_ascii=False),flush=True)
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
 assert report['bytes']<2_000_000_000;put(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
