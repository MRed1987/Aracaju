"""Constrained replacement of two audited public structures in the exact full v3.8 world."""
from audit import Saved,sha,PREFIX,BASE_SHA,BOUNDS,LABELS,extract,Polygon,Point
import sys
from nbt import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from planning import plan_site,connectivity
from ornaments import details,PALETTE
from preview import render,facade
from PIL import Image
import sys,json,zipfile,subprocess,shutil,base64,gzip,uuid,random,math,collections,copy
HERE=Path(__file__).resolve().parent
OUT='Aracaju_Cultural_Center_v3.9.0.zip'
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
def write_regions(world,root,kind,updates):
 groups=collections.defaultdict(dict)
 for (cx,cz),raw in updates.items():groups[cx//32,cz//32][cx%32+32*(cz%32)]=raw
 unchanged=0
 for (rx,rz),up in groups.items():
  src=world.region(rx*32,rz*32,kind);dst=root/kind/src.name;old=rawchunks(src)
  rewrite_region(src,up,dst);new=rawchunks(dst)
  for i,s in old.items():
   if i not in up:assert new[i]==s;unchanged+=1
  for i,s in up.items():assert read_region_chunk(dst,rx*32+i%32,rz*32+i//32)==s
 return len(groups),unchanged
class New:
 def __init__(self,world,plan):self.world=world;self.plan=plan
 def get(self,x,y,z):return self.plan.get((x,y,z),(None,{}))[0] or self.world.get(x,y,z)
def state_at(ch,x,y,z):
 s=ch.sections.get(y//16)
 return s.palette[int(s.decode()[y%16,z%16,x%16])] if s else state('air')
def archive_nbt(e):return base64.b64encode(val(10,e)).decode()
def verify_terrain(world,root,plan):
 chunks=collections.defaultdict(dict);archives=[];edits=0;verified=0;changed_cells=set()
 for p,(b,props) in plan.items():
  x,y,z=p;ch=world.chunk(x//16,z//16);orig=state_at(ch,x,y,z);new=state(b,props)
  if val(10,orig)!=val(10,new):chunks[x//16,z//16][p]=(b,props)
 updates={}
 for (cx,cz),ls in chunks.items():
  original=read_region_chunk(world.region(cx,cz),cx,cz);before=Chunk(original);ch=Chunk(original)
  expected={}
  for (x,y,z),(b,props) in ls.items():
   sy=y//16
   if sy not in ch.sections:
    # A new roof rises into a previously all-air section. Preserve an existing
    # biome-only section if present; otherwise inherit nearest existing biome palette.
    assert b!='air' and -127<=sy<=127
    present=next((d for d in listv(ch.d,'sections') if get(d,'Y')==sy),None)
    if present is None:
     nearest=min(ch.sections.values(),key=lambda sec:abs(sec.sy-sy))
     present={'Y':T(1,sy),'biomes':copy.deepcopy(nearest.d.get('biomes',T(10,{'palette':T(9,(8,['minecraft:plains']))})))}
     listv(ch.d,'sections').append(present)
    assert 'block_states' not in present
    present['block_states']=T(10,{'palette':T(9,(10,[state('air')]))})
    ch.sections[sy]=Section(present)
   ch.set(x,y,z,b,props);expected[y//16,y%16,z%16,x%16]=val(10,state(b,props));changed_cells.add((x,y,z))
  if 'block_entities' in ch.d:
   keep=[]
   for e in listv(ch.d,'block_entities'):
    p=tuple(get(e,k) for k in ('x','y','z'))
    if p in ls:archives.append({'pos':p,'chunk':[cx,cz],'nbt':archive_nbt(e)})
    else:keep.append(e)
   ch.d['block_entities']=T(9,(10,keep))
  for sec in ch.sections.values():sec.save()
  ch.d['isLightOn']=T(1,0)
  hs=get(ch.d,'Heightmaps',{});base=int(get(ch.d,'yPos',-127))*16
  # Only changed columns of previously present heightmaps are touched.
  for k,(t,raw) in list(hs.items()):
   bits=12 if len(raw)==416 else next((b for b in range(9,14) if len(raw)==8*math.ceil(256/(64//b))),None);assert bits
   a=unpack_longs(raw,bits,256)
   for x,z in ch.changed:
    ignore=set()
    if k.startswith('MOTION_BLOCKING') or k.startswith('OCEAN_FLOOR'):
     ignore|={n for s in ch.sections.values() for n in s.names if n.endswith(('_carpet','_tulip','_sapling')) or n in ('short_grass','fern','dandelion','poppy','allium','cornflower','oxeye_daisy','chain','lightning_rod','end_rod','lantern','light')}
    if k.startswith('OCEAN_FLOOR'):ignore|={'water','lava','kelp','kelp_plant','seagrass','tall_seagrass'}
    if k=='MOTION_BLOCKING_NO_LEAVES':ignore|={n for s in ch.sections.values() for n in s.names if n.endswith('_leaves')}
    a[z*16+x]=max(0,ch.top(x,z,ignore)[0]+1-base)
   hs[k]=T(12,pack_longs(a,bits))
  data=encode(ch.name,ch.d);check=Chunk(data);assert before.sections.keys()<=check.sections.keys()
  for sy,newsec in check.sections.items():
   oldsec=before.sections.get(sy)
   if oldsec is None:
    assert any(q[0]==sy for q in expected)
    oldsec=Section({'Y':T(1,sy),'block_states':T(10,{'palette':T(9,(10,[state('air')]))})})
   A=oldsec.decode().ravel();B=newsec.decode().ravel()
   ap=[val(10,p) for p in oldsec.palette];bp=[val(10,p) for p in newsec.palette]
   allids={v:i for i,v in enumerate(set(ap+bp))}
   diff=np.flatnonzero(np.array([allids[v] for v in ap])[A]!=np.array([allids[v] for v in bp])[B])
   es={y*256+z*16+x:s for (sy0,y,z,x),s in expected.items() if sy0==sy}
   assert set(diff.tolist())==set(es),(cx,cz,sy,len(diff),len(es))
   assert all(bp[B[i]]==s for i,s in es.items());verified+=4096-len(diff)
  # Independently verify all unrelated top-level fields, block entity order and unmodified section metadata.
  for name,k in before.d.items():
   if name not in ('sections','Heightmaps','isLightOn','block_entities'):assert k==check.d[name],(cx,cz,name)
  if 'block_entities' in before.d:
   keep=[val(10,e) for e in listv(before.d,'block_entities') if tuple(get(e,k) for k in ('x','y','z')) not in ls]
   assert keep==[val(10,e) for e in listv(check.d,'block_entities')]
  for k,(t,oldraw) in get(before.d,'Heightmaps',{}).items():
   newraw=get(get(check.d,'Heightmaps',{}),k);bits=12 if len(oldraw)==416 else next(b for b in range(9,14) if len(oldraw)==8*math.ceil(256/(64//b)))
   diff=np.flatnonzero(unpack_longs(oldraw,bits,256)!=unpack_longs(newraw,bits,256))
   assert all((i%16,i//16) in ch.changed for i in diff)
  updates[cx,cz]=data;edits+=len(ls)
 nr,unchanged=write_regions(world,root,'region',updates)
 return {'changed_voxels':edits,'unchanged_voxels_verified_in_changed_chunks':verified,'changed_terrain_chunks':len(updates),'changed_terrain_regions':nr,'unchanged_terrain_chunk_streams':unchanged},archives,changed_cells
def entity_model(r,root):
 name='structure39_'+r['id'];p=r['pos'];els=[];tex={}
 for a,b,col in r['parts']:
  lo=[round(8+16*(x-c)/SCALE,5) for x,c in zip(a,p)];hi=[round(8+16*(x-c)/SCALE,5) for x,c in zip(b,p)]
  assert all(-16<=x<y<=32 for x,y in zip(lo,hi)),(name,lo,hi)
  tex[col]='aracaju:item/structure39_'+col
  els.append({'from':lo,'to':hi,'faces':{f:{'texture':'#'+col,'uv':[0,0,16,16]} for f in ('north','south','east','west','up','down')}})
 put(root/'assets/aracaju/models/item'/(name+'.json'),{'ambientocclusion':False,'textures':tex,'elements':els});put(root/'assets/aracaju/items'/(name+'.json'),{'model':{'type':'minecraft:model','model':'aracaju:item/'+name}})
 uid=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v39/'+r['id']);r.update(uuid=str(uid),asset_model=name,scale=[SCALE]*3)
 e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v39','structure39_object','structure39_'+r['site']])),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.3),'width':T(5,9.),'height':T(5,9.),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:'+name)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[SCALE]*3)),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
 return e
RETIRE={'v12_museu':804,'v13_museu':21,'historic37_museu':22,'historic37_alfandega':112}
def replace_entities(world,root,work,records,z,changed):
 modelroot=work/'assets';tex=modelroot/'assets/aracaju/textures/item';tex.mkdir(parents=True,exist_ok=True)
 for k,c in PALETTE.items():
  im=Image.new('RGB',(16,16));r=random.Random('structure39'+k);im.putdata([tuple(max(0,min(255,j+r.randint(-3,3))) for j in c) for _ in range(256)]);im.save(tex/f'structure39_{k}.png')
 groups=collections.defaultdict(list)
 for r in records:
  e=entity_model(r,modelroot);x,y,zz=r['pos'];groups[math.floor(x/16),math.floor(zz/16)].append(e)
 candidates=set(groups)
 for site in ('museu','alfandega'):
  x0,x1,z0,z1,_,_=BOUNDS[site]
  candidates|={(cx,cz) for cx in range(x0//16-1,(x1-1)//16+2) for cz in range(z0//16-1,(z1-1)//16+2)}
 rec=collections.Counter();arch=[];updates={};kept=0
 for cx,cz in sorted(candidates):
  raw=read_region_chunk(world.region(cx,cz,'entities'),cx,cz)
  if raw:name,d=Reader(raw).root();orig=list(listv(d,'Entities'))
  elif (cx,cz) in groups:name='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))};orig=[]
  else:continue
  keep=[];removed=0
  for e in orig:
   tags=set(listv(e,'Tags'));match=tags&RETIRE.keys()
   if match:
    assert len(match)==1 and get(e,'id') in ('minecraft:block_display','minecraft:item_display','minecraft:text_display'),(match,get(e,'id'))
    tag=next(iter(match));rec[tag]+=1;arch.append({'chunk':[cx,cz],'tag':tag,'nbt':archive_nbt(e)});removed+=1
   else:
    p=listv(e,'Pos')
    if len(p)==3 and tuple(map(math.floor,p)) in changed:raise RuntimeError(('unrelated entity within replacement',get(e,'id'),p,tags))
    keep.append(e)
  add=groups.get((cx,cz),[])
  if not removed and not add:continue
  d['Entities']=T(9,(10,keep+add));encoded=encode(name,d);check=listv(Reader(encoded).root()[1],'Entities')
  assert [val(10,e) for e in check]==[val(10,e) for e in keep+add]
  kept+=len(keep);updates[cx,cz]=encoded
 assert dict(rec)==RETIRE,rec
 nr,unc=write_regions(world,root,'entities',updates)
 res=root/'resources.zip';res.write_bytes(z.read(PREFIX+'resources.zip'))
 with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as a:
  old={x.filename:(x.CRC,x.file_size) for x in a.infolist()}
  for f in sorted(modelroot.rglob('*')):
   if f.is_file():n=f.relative_to(modelroot).as_posix();assert n not in old;a.write(f,n)
 with zipfile.ZipFile(res) as a:assert a.testzip() is None and all((a.getinfo(n).CRC,a.getinfo(n).file_size)==v for n,v in old.items())
 return {'retired_display_models':sum(rec.values()),'retired_tags':dict(rec),'new_facade_display_models':len(records),'new_cuboid_parts':sum(len(r['parts']) for r in records),'unrelated_entity_nbt_preserved':kept,'unchanged_entity_chunk_streams':unc,'changed_entity_regions':nr},arch
def make(base,work):
 assert sha(base)==BASE_SHA
 root=work/'overlay'/PREFIX;root.mkdir(parents=True,exist_ok=True);overlay=work/'overlay';z=zipfile.ZipFile(base);world=Saved(z,work/'partial')
 audit=json.loads((work/'audit.json').read_text())
 plan={};sites={};tests=[];arrivals={};buildings={};extents={}
 for k,i in audit.items():
  v,n,e=extract(world,BOUNDS[k]);data=np.load(work/(k+'.npz'));assert np.array_equal(v,data['v']) and list(n)==list(data['names']),k
  b,p,protect,extra,street=plan_site(k,i,world,e)
  assert len(b.mask)==i['footprint_cells'] and all(Polygon(i['mapped_outline']).covers(Point(x+.5,zz+.5)) for x,zz in b.cols)
  assert not set(plan)&set(p)
  plan.update(p);buildings[k]=b
  sites[k]={'name':LABELS[k],'native_bounds':[b.x0,b.x1,b.z0,b.z1],'ground_y':b.ground,'mapped_footprint_cells':len(b.mask),'protected_neighbor_columns':sorted(protect),'old_shell_extra_columns':sorted(extra),'osm_id':i['osm_id'],'osm_type':i['osm_type'],'mapped_outline':i['mapped_outline'],'native_design_cells':len(b.blocks),'ports':b.ports,'rooms':b.rooms,'frontage':street}
  for t in b.tests:tests.append({**t,'site':k})
  for p0 in street['verified_approaches']:
   path=p0['path'];X,Y,Z=path[-1]
   tests.extend([{'site':k,'label':'outside pedestrian pavement','pos':[X,Y-1,Z]},{'site':k,'label':'clear approach','pos':[X,Y,Z]}])
  for obj in street['visitor_objects']:
   tests.append({'site':k,'label':obj['type'],'pos':obj['positions'][0]})
  X,Y,Z=street['verified_approaches'][len(b.ports)//2]['path'][-1]
  arrivals[k]=[X+.5,Y,Z+.5];sites[k]['arrival']=arrivals[k]
  # Accurate physical scene: building footprint, old overhangs, exact frontage and nearby garden.
  x0,x1,z0,z1=b.x0,b.x1,b.z0,b.z1
  if b.east:x1+=10
  else:x0-=10
  extents[k]={(x,zz) for x in range(x0,x1) for zz in range(z0,z1)}|extra
 new=New(world,plan);records=[]
 for k,b in buildings.items():
  s=sites[k];s['circulation_validation']=connectivity(b,new)
  for port in b.ports:
   for v in range(port['v0'],port['v1']+1):
    x,y,zz=b.world(port['u'],1,v);assert new.get(x,y,zz) in AIR and new.get(x,y+1,zz) in AIR and new.get(x,y-1,zz) not in AIR
  s['verified_clear_portals']=len(b.ports)
  X,Y,Z=map(math.floor,arrivals[k]);assert new.get(X,Y-1,Z) not in AIR and all(new.get(X,Y+d,Z) in AIR for d in (0,1,2))
  r=details(k,b,new);records+=r;s['new_relief_models']=len(r);s['new_relief_cuboids']=sum(len(s0['parts']) for s0 in r)
  before={(x,y,zz):world.get(x,y,zz) for x,zz in extents[k] for y in range(b.ground-1,b.ground+33) if world.get(x,y,zz) not in AIR}
  after={(x,y,zz):new.get(x,y,zz) for x,zz in extents[k] for y in range(b.ground-1,b.ground+33) if new.get(x,y,zz) not in AIR}
  preview=overlay/'previews'/f'Aracaju_v3.9_{k}_reconstruction.png';preview.parent.mkdir(parents=True,exist_ok=True);render(preview,b,before,after,r,LABELS[k])
  facade(overlay/'previews'/f'Aracaju_v3.9_{k}_facade.png',b,after,r,LABELS[k])
 for t in tests:t['expected']=new.get(*t['pos'])
 ts,be,changed=verify_terrain(world,root,plan);es,retired=replace_entities(world,root,work,records,z,changed)
 assert ts['changed_voxels']>15000 and len(records)>100
 oldpath='datapacks/aracaju_centro_historico/data/centro/function/goto.mcfunction';txt=z.read(PREFIX+oldpath).decode();tour37=json.loads(z.read('historic_validation.json'))['tour_destinations'];lines=txt.splitlines()
 for k,p in arrivals.items():
  i=next(i for i,t in enumerate(tour37,1) if t['site']==k);find=[j for j,s in enumerate(lines) if f'matches {i} run tp' in s];assert len(find)==1
  x,y,zz=p;yaw=90 if buildings[k].east else -90
  lines[find[0]]=f'execute if score @s centro37_goto matches {i} run tp @s {x} {y} {zz} {yaw} 0'
 put(root/oldpath,'\n'.join(lines)+'\n')
 path='datapacks/aracaju_centro_historico/data/centro/function/tour.mcfunction';put(root/path,z.read(PREFIX+path).decode().replace('CENTRO HISTÓRICO 3.8','CENTRO HISTÓRICO 3.9'))
 path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';put(root/path,z.read(PREFIX+path).decode().replace('Centro Histórico v3.8','Centro Histórico v3.9'))
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Cultural Center v3.9.0');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 report={'verified_stats':{**ts,**es,'rebuilt_native_landmarks':2,'mapped_footprint_cells':sum(s['mapped_footprint_cells'] for s in sites.values()),'protected_neighbor_columns':sum(len(s['protected_neighbor_columns']) for s in sites.values()),'verified_clear_portals':sum(s['verified_clear_portals'] for s in sites.values()),'connected_native_staircases':sum(s['circulation_validation']['connected_staircases'] for s in sites.values()),'visitor_objects':sum(len(s['frontage']['visitor_objects']) for s in sites.values()),'paved_or_furnished_cells':sum(len(s['frontage']['paved_or_furnished_cells']) for s in sites.values())},'sites':sites,'test_samples':tests,'relief_samples':[max((r for r in records if r['site']==k),key=lambda q:len(q['parts'])) for k in buildings],'limitations':['Actual public OSM footprints are rasterized one block per metre; elevations, specific roof shapes, annex layouts and furnishings are reference-informed approximations rather than surveyed dimensional replicas.','The western neighboring taller structure overlaps the museum raster; original columns were preserved rather than guessing ownership. Ambiguous adjacent southern structures were not cleared.','Museum has physical stairs and double-height central atrium, original display furniture and decorative terminals; no reproduced copyrighted exhibits or real working interactive screens. Centro Cultural library and stage are original approximations of use.','Nearby native benches, planters and short paved approaches are inferred embellishments, not exact historic street furniture. Existing traffic infrastructure and unrelated entities retained.','Offline geometry renders, not Minecraft client screenshots. The official server tests actual loading, not client visual appearance or FPS.']}
 put(work/'cultural_validation.json',report);put(overlay/'cultural_validation.json',report)
 put(work/'cultural_ornaments.json',records);put(overlay/'cultural_ornaments.json',records)
 with gzip.open(overlay/'cultural_retired_nbt.json.gz','wt') as f:json.dump({'encoding':'base64 NBT compound payload','removed_display_entities':retired,'removed_block_entities':be},f)
 shutil.copyfile(overlay/'cultural_retired_nbt.json.gz',work/'cultural_retired_nbt.json.gz')
 print('STRUCTURES VERIFIED',json.dumps(report['verified_stats']),flush=True)
def package(base,work):
 overlay=work/'overlay';out=work/OUT;assert json.loads((work/'server_test_results.json').read_text())['success']
 names=[f.relative_to(overlay).as_posix() for f in overlay.rglob('*') if f.is_file()]
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*names],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()};assert old.keys()<=new.keys()
  unchanged=terrain=0;changed_terrain=[]
  for n,i in old.items():
   if n not in names:assert (i.CRC,i.file_size)==(new[n].CRC,new[n].file_size),n;unchanged+=1
   if n.startswith(PREFIX+'region/') and n.endswith('.mca'):
    if n not in names:terrain+=1
    else:changed_terrain.append(n)
  assert terrain+len(changed_terrain)==1432 and len(changed_terrain)==json.loads((work/'cultural_validation.json').read_text())['verified_stats']['changed_terrain_regions']
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain,'changed_terrain_regions':changed_terrain,'previous_resource_entries_preserved':True}
 assert report['bytes']<2_000_000_000;put(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
