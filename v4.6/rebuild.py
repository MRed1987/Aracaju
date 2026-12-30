"""Native residential quarters on exact SHA-verified v4.5."""
from pathlib import Path
from audit import Saved,sha,PREFIX,BASE_SHA,extract
from nbt import *
import sys,json,zipfile,subprocess,shutil,base64,gzip,uuid,random,math,collections,copy,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from design import plan_area,AIR
from preview import overview,detail
OUT='Aracaju_Bairros_Vivos_v4.6.0.zip'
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
def verify_terrain(world,root,plan,new_beds):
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
  added_bes=[]
  for p,part in new_beds.items():
   if (p[0]//16,p[2]//16)!=(cx,cz):continue
   assert p in ls and ls[p][0].endswith('_bed') and ls[p][1]['part']==part
   x,y,z=p;added_bes.append({'id':T(8,'minecraft:bed'),'x':T(3,x),'y':T(3,y),'z':T(3,z)})
  if 'block_entities' in ch.d or added_bes:
   keep=[]
   for e in listv(ch.d,'block_entities'):
    p=tuple(get(e,k) for k in ('x','y','z'))
    if p in ls:archives.append({'pos':p,'chunk':[cx,cz],'nbt':archive_nbt(e)})
    else:keep.append(e)
   ch.d['block_entities']=T(9,(10,keep+added_bes))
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
  if 'block_entities' in before.d or added_bes:
   keep=[val(10,e) for e in listv(before.d,'block_entities') if tuple(get(e,k) for k in ('x','y','z')) not in ls]
   assert keep+[val(10,e) for e in added_bes]==[val(10,e) for e in listv(check.d,'block_entities')]
  for k,(t,oldraw) in get(before.d,'Heightmaps',{}).items():
   newraw=get(get(check.d,'Heightmaps',{}),k);bits=12 if len(oldraw)==416 else next(b for b in range(9,14) if len(oldraw)==8*math.ceil(256/(64//b)))
   diff=np.flatnonzero(unpack_longs(oldraw,bits,256)!=unpack_longs(newraw,bits,256))
   assert all((i%16,i//16) in ch.changed for i in diff)
  updates[cx,cz]=data;edits+=len(ls)
 nr,unchanged=write_regions(world,root,'region',updates)
 return {'changed_voxels':edits,'unchanged_voxels_verified_in_changed_chunks':verified,'changed_terrain_chunks':len(updates),'changed_terrain_regions':nr,'unchanged_terrain_chunk_streams':unchanged},archives,changed_cells
def new_entity(r,kind):
 uid=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v44/'+r['id']);r['uuid']=str(uid)
 common={'UUID':T(11,uid.bytes),'Pos':T(9,(6,r['pos'])),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[float(r.get('yaw',0.)),0.])),'Tags':T(9,(8,['aracaju_v44','orla44_'+kind]))}
 if kind=='fish':
  # Real native swimming entity; persistent and bucket-origin prevents despawn.
  return {**common,'id':T(8,'minecraft:tropical_fish'),'PersistenceRequired':T(1,1),'FromBucket':T(1,1),'Health':T(5,3.),'Air':T(2,300),'Variant':T(3,65536 if int(r['id'][-1])==0 else 918273)}
 scale=float(r['scale'])
 return {**common,'id':T(8,'minecraft:text_display'),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.3),'width':T(5,6.),'height':T(5,2.),'shadow_radius':T(5,0.),'text':T(8,json.dumps({'text':r['text'],'color':'white','bold':True},ensure_ascii=False)),'line_width':T(3,350),'background':T(3,-16777216),'text_opacity':T(1,-1),'shadow':T(1,1),'alignment':T(8,'center'),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[scale,scale,scale])),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
def entity_key(e):
 return get(e,'id'),tuple(listv(e,'Pos')),tuple(listv(e,'Tags'))
def append_entities(world,root,signs,retire):
 groups=collections.defaultdict(list)
 keys={(e['id'],tuple(e['pos']),tuple(e['tags'])) for e in retire}
 assert len(keys)==len(retire)
 for r in signs:
  e=new_entity(r,'sign');x,y,z=r['pos'];groups[math.floor(x/16),math.floor(z/16)].append(e)
 for e in retire:
  x,y,z=e['pos'];groups[math.floor(x/16),math.floor(z/16)]
 updates={};kept=0;seen=set();archives=[]
 for (cx,cz),added in groups.items():
  raw=read_region_chunk(world.region(cx,cz,'entities'),cx,cz)
  if raw:name,d=Reader(raw).root();orig=list(listv(d,'Entities'))
  else:name='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))};orig=[]
  keep=[]
  for e in orig:
   key=entity_key(e)
   if key in keys:
    assert key not in seen;seen.add(key)
    archives.append({'chunk':[cx,cz],'id':key[0],'pos':key[1],'tags':key[2],'nbt':archive_nbt(e)})
   else:keep.append(e)
  for e in added:assert all(get(e,'UUID')!=get(o,'UUID') for o in orig)
  d['Entities']=T(9,(10,keep+added));encoded=encode(name,d);check=listv(Reader(encoded).root()[1],'Entities')
  assert [val(10,e) for e in check]==[val(10,e) for e in keep+added]
  kept+=len(keep);updates[cx,cz]=encoded
 assert seen==keys
 nr,unchanged=write_regions(world,root,'entities',updates)
 return {'new_text_displays':len(signs),'existing_records_verified_in_modified_entity_chunks':kept,'unchanged_entity_chunk_streams':unchanged,'changed_entity_regions':nr,'retired_existing_entities':len(seen)},archives
def make(base,work):
 assert sha(base)==BASE_SHA;overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(base);world=Saved(z,work/'partial');audit=json.loads((work/'audit.json').read_text())
 areas={};plan={};beds={};report={};totals=collections.Counter();selected=[];allchecks=[]
 for k,r in audit.items():
  data=np.load(work/(k+'.npz'));v,n,e=extract(world,r['bounds'])
  assert np.array_equal(v,data['v']) and list(n)==list(data['names']),k
  assert e==json.loads((work/(k+'_entities.json')).read_text()),k
  a=plan_area(k,r,data,e,world);areas[k]=a
  for x,y,z0 in a.plan:
   Z,X=z0-a.z0,x-a.x0
   assert int(a.owner[Z,X])>0 and not (a.lock[Z,X] or a.road[Z,X] or a.public[Z,X]) and a.traffic[Z,X]>5.2
  assert not set(plan)&set(a.plan);plan.update(a.plan);beds.update(a.beds)
  counts=collections.Counter(g['kind'] for h in a.houses for g in h['groups'])
  totals.update(counts)
  totals.update({'matched_enhanced_buildings':len(a.houses),'mapped_candidates_audited':len(r['records']),'furnished_buildings':sum(bool(h['groups']) for h in a.houses),'new_furniture_groups':sum(counts.values()),'native_facade_material_swaps':sum(h['facade_blocks'] for h in a.houses),'furnished_floors':sum(f['groups']>0 for h in a.houses for f in h['floor_reports']),'new_native_exterior_doors':sum(bool(h['new_native_door']) for h in a.houses),'new_bed_blocks':len(a.beds),'prior_entity_anchors_in_audits_preserved':len(e)})
  report[k]={'houses':a.houses,'count_by_kind':dict(counts),'rejections':dict(a.rejections),'mapped_candidates':len(r['records']),'existing_entity_anchors':len(e)}
  (overlay/'previews').mkdir(parents=True,exist_ok=True)
  overview(a,overlay/'previews'/f'Aracaju_v4.6_{k}_overview.png')
  detail(a,overlay/'previews'/f'Aracaju_v4.6_{k}_detail.png')
  # Check all planned native bed parts and every doorway. For other native
  # fixtures sample one group per type per building/floor, and a clear approach
  # per floor. All changed block states checked independently in verify_terrain.
  seen=set()
  for s in a.samples:
   p=tuple(s['pos']);x,y,z0=p
   expected=a.plan[p][0] if p in a.plan else get(state_at(world.chunk(x//16,z0//16),x,y,z0),'Name').split(':',1)[-1]
   s['expected']=expected;allchecks.append(s)
   group=(s['building'],y,s['label'])
   if p in a.beds:s['bed_part']=a.beds[p];s['state_properties']=a.plan[p][1];selected.append(s)
   elif s['label'].startswith('new native exterior door'):s['state_properties']=a.plan[p][1];selected.append(s)
   elif group not in seen:seen.add(group);selected.append(s)
  print('PLANNED',k,len(a.plan),len(a.houses),dict(counts),dict(a.rejections),flush=True)
 assert totals['matched_enhanced_buildings']>=30 and totals['new_furniture_groups']>=100 and totals['new_bed_blocks']>=30
 # Each bed consists of two neighboring, supported correctly oriented parts.
 for p,part in beds.items():
  x,y,z0=p;b,props=plan[p];dx,dz={'north':(0,-1),'south':(0,1),'east':(1,0),'west':(-1,0)}[props['facing']];q=(x+dx,y,z0+dz) if part=='foot' else (x-dx,y,z0-dz)
  assert beds[q]!=part and plan[q][0]==b and plan[q][1]['facing']==props['facing']
 stats,archives,changed=verify_terrain(world,root,plan,beds)
 assert not archives and set(beds)<=changed
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Bairros Vivos v4.6.0');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 totals['functional_bed_pairs']=len(beds)//2
 verified={**stats,**dict(totals),'new_bed_block_entities':len(beds),'existing_block_entities_retired':0,'changed_entity_regions':0,'audited_locality_samples':len(areas)}
 report={'verified_stats':verified,'areas':report,'test_samples':selected,'all_planned_fixture_checks':len(allchecks),'signs':[],'fish':[],'source':json.loads((work/'residential_source.json').read_text()),'limitations':['Residences include explicitly tagged dwellings and smaller generic footprints near residential streets. The latter are inferred use, not confirmed private residences. Locality names are approximate vicinity, not administrative boundaries.','Existing native floor heights, windows, roofs and known access paths are retained; furniture and facade palette are original approximations, not measured private room plans. Existing decor, visible entities and traffic remain unchanged. No mapped gardens or street network altered.','Only verified floor connectivity and matching native shell changed; unknown or conflicting buildings were skipped. Native bed pairs include vanilla bed block entities. Preview images are offline saved-block projections, not client screenshots.']}
 put(work/'residential_validation.json',report);put(overlay/'residential46_validation.json',report)
 print('RESIDENTIAL VERIFIED',json.dumps(verified),flush=True)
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
  assert terrain+len(changed_terrain)==1432 and len(changed_terrain)==json.loads((work/'residential_validation.json').read_text())['verified_stats']['changed_terrain_regions']
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
  assert not any(n.startswith(PREFIX+'datapacks/') for n in names)
  assert len([n for n in names if n.startswith(PREFIX+'entities/') and n.endswith('.mca')])==json.loads((work/'residential_validation.json').read_text())['verified_stats']['changed_entity_regions']
  assert (old[PREFIX+'resources.zip'].CRC,old[PREFIX+'resources.zip'].file_size)==(new[PREFIX+'resources.zip'].CRC,new[PREFIX+'resources.zip'].file_size)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain,'changed_terrain_regions':changed_terrain,'resource_pack_byte_identical':True}
 assert report['bytes']<2_000_000_000;put(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
