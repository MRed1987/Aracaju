"""Native commercial corridors on the exact SHA-verified complete v3.9 world."""
from pathlib import Path
from audit import Saved,sha,PREFIX,BASE_SHA,extract
from nbt import *
import sys,json,zipfile,subprocess,shutil,base64,gzip,uuid,random,math,collections,copy,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from design import plan_area,AIR
from preview import overview,detail
OUT='Aracaju_Living_Centro_v4.0.0.zip'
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
def sign_entity(r):
 uid=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v40/'+r['id']);r['uuid']=str(uid)
 # Set a native drawable text label, no mods, logos, or external resource changes.
 return {'id':T(8,'minecraft:text_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,r['pos'])),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[float(r['yaw']),0.])),'Tags':T(9,(8,['aracaju_v40','centro40_sign'])),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.3),'width':T(5,5.),'height':T(5,2.),'shadow_radius':T(5,0.),'text':T(8,json.dumps({'text':r['text'],'color':'white','bold':True},ensure_ascii=False)),'line_width':T(3,180),'background':T(3,-16777216),'text_opacity':T(1,-1),'shadow':T(1,1),'alignment':T(8,'center'),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[1.6,1.6,1.6])),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
def append_signs(world,root,signs,changed,areas):
 groups=collections.defaultdict(list)
 for r in signs:
  e=sign_entity(r);X,Y,Z=r['pos'];groups[math.floor(X/16),math.floor(Z/16)].append(e)
 updates={};kept=0;all_existing=0
 # Verify all existing entity records across both audited zones, not only new sign chunks.
 for a in areas.values():
  x0,x1,z0,z1,_,_=a.info['bounds']
  for cx in range(x0//16,(x1-1)//16+1):
   for cz in range(z0//16,(z1-1)//16+1):
    raw=read_region_chunk(world.region(cx,cz,'entities'),cx,cz)
    if raw:
     name,d=Reader(raw).root();orig=list(listv(d,'Entities'))
    else:
     name='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))};orig=[]
    all_existing+=len(orig)
    added=groups.get((cx,cz),[])
    if not added:continue
    for e in added:
     assert all(get(e,'UUID')!=get(o,'UUID') for o in orig)
    d['Entities']=T(9,(10,orig+added));encoded=encode(name,d);check=listv(Reader(encoded).root()[1],'Entities')
    assert [val(10,e) for e in check]==[val(10,e) for e in orig+added]
    kept+=len(orig);updates[cx,cz]=encoded
 assert sum(len(groups[k]) for k in updates)==len(signs)
 nr,unchanged=write_regions(world,root,'entities',updates)
 return {'new_text_displays':len(signs),'existing_entities_in_audited_chunks_preserved':all_existing,'existing_entity_records_verified_in_modified_chunks':kept,'unchanged_entity_chunk_streams':unchanged,'changed_entity_regions':nr,'retired_existing_entities':0}
def make(base,work):
 assert sha(base)==BASE_SHA;overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(base);world=Saved(z,work/'partial');audit=json.loads((work/'audit.json').read_text())
 areas={};plan={};signs=[];samples=[];report={};totals=collections.Counter()
 for k,r in audit.items():
  data=np.load(work/(k+'.npz'));v,n,e=extract(world,r['bounds'])
  assert np.array_equal(v,data['v']) and list(n)==list(data['names']),k
  # The committed audit was made from the exact base; re-check the complete extracted entity descriptors.
  previous=json.loads((work/(k+'_entities.json')).read_text());assert e==previous,k
  a=plan_area(k,r,data,e);areas[k]=a
  assert not set(plan)&set(a.plan);plan.update(a.plan);signs+=a.signs
  for s in a.samples:s['site']=k
  samples+=a.samples
  for (x,y,z0),(b,p) in a.plan.items():
   assert not a.at(x,z0,a.protect) and not a.at(x,z0,a.road) and a.at(x,z0,a.traffic,0)>5.1
   if k=='market':
    assert a.at(x,z0,a.exterior_exception) and z0+.5<-11772 and not a.at(x,z0,a.building)
  counts=collections.Counter(o['kind'] for o in a.objects)
  totals.update(counts);totals['paved_cells']+=len(a.paved);totals['furnished_shops']+=len(a.shops)
  report[k]={'mapped_pedestrian_ways':r['streets'],'paved_cells':len(a.paved),'shop_bays':a.shops,'objects':a.objects,'count_by_kind':dict(counts),'existing_entity_anchors_in_audit':len(e),'verified_clear_bypasses':len(a.objects),'market_plaza_exception_cells':int(a.exterior_exception.sum())}
  (overlay/'previews').mkdir(parents=True,exist_ok=True)
  overview(a,overlay/'previews'/f'Aracaju_v4.0_{k}_overview.png');detail(a,overlay/'previews'/f'Aracaju_v4.0_{k}_detail.png')
  print('PLANNED',k,len(a.paved),len(a.shops),dict(counts),flush=True)
 assert totals['paved_cells']>=12000 and totals['furnished_shops']>=3 and totals['stall']>=8
 stats,archives,changed=verify_terrain(world,root,plan)
 # No prior block entities may be removed; this is a strictly conservative improvement.
 assert not archives,('existing block entity affected',len(archives))
 es=append_signs(world,root,signs,changed,areas)
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Living Centro v4.0.0');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 totals=dict(totals)
 verified={**stats,**es,**totals,'mapped_pedestrian_streets':3,'protected_market_model_entities_retired':0,'existing_block_entities_retired':0,'verified_clear_bypasses':sum(len(a.objects) for a in areas.values())}
 # Enough representative real blocks to exercise every object type and all shop entrances.
 selected=[]
 for k,a in areas.items():
  pools=collections.defaultdict(list)
  for s in a.samples:pools[s['label']].append(s)
  for label,pool in pools.items():
   number=len(pool) if label.startswith('shop') else min(3,len(pool))
   selected.extend(pool[round(i*(len(pool)-1)/max(1,number-1))] for i in range(number))
  # sample the paving in more spatially distributed positions
  pp=list(a.paved.items())
  for i in range(10):
   (x,z0),y=pp[round(i*(len(pp)-1)/9)];selected.append({'site':k,'label':'distributed pavement','pos':[x,y,z0],'expected':a.now(x,y,z0)})
 # Preserve exact raw air/light states in untouched sample cells, not the normalized audit name.
 for sample in selected:
  x,y,z0=sample['pos']
  if (x,y,z0) not in plan:
   sample['expected']=get(state_at(world.chunk(x//16,z0//16),x,y,z0),'Name').split(':',1)[-1]
 report={'verified_stats':verified,'areas':report,'test_samples':selected,'signs':signs,'source':json.loads((work/'pedestrian_source.json').read_text()),'limitations':['1 metre horizontal raster of named OpenStreetMap pedestrian centerlines; mosaic design inspired by publicly documented calçadão, not an exact survey of each stone.','Three original shop bays fit actual mapped commercial shells and clear floor paths. Furnishings and layouts are inferred; generic Portuguese labels do not claim exact real-life brand or shop interior.','Market plaza changes are constrained to the audited open northern exterior, outside previous market buildings and conservative existing display buffers. Existing market models and traffic retained.','Native fixed vendor stalls, seats, planters and light fixtures; no new moving NPC or vehicle simulation in this stage.','Geometry previews show actual stored blocks, not Minecraft client screenshots; display entities omitted from preview.']}
 put(work/'centro_validation.json',report);put(overlay/'centro40_validation.json',report)
 print('CENTRO VERIFIED',json.dumps(verified),flush=True)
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
  assert terrain+len(changed_terrain)==1432 and len(changed_terrain)==json.loads((work/'centro_validation.json').read_text())['verified_stats']['changed_terrain_regions']
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
  assert (old[PREFIX+'resources.zip'].CRC,old[PREFIX+'resources.zip'].file_size)==(new[PREFIX+'resources.zip'].CRC,new[PREFIX+'resources.zip'].file_size)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain,'changed_terrain_regions':changed_terrain,'resource_pack_byte_identical':True}
 assert report['bytes']<2_000_000_000;put(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
