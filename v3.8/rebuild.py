"""Constrained replacement of two audited public structures in the exact full v3.7 world."""
from audit import Saved,sha,PREFIX,BASE_SHA,BOUNDS,LABELS,extract,Polygon,Point
import sys
from nbt import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from design import palace,church
from ornaments import details,PALETTE
from preview import render
from PIL import Image
import sys,json,zipfile,subprocess,shutil,base64,gzip,uuid,random,math,collections,copy
HERE=Path(__file__).resolve().parent
OUT='Aracaju_Architectural_Reconstruction_v3.8.0.zip'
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
    # The new bell tower rises into a previously all-air section. Preserve an existing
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
 name='structure38_'+r['id'];p=r['pos'];els=[];tex={}
 for a,b,col in r['parts']:
  lo=[round(8+16*(x-c)/SCALE,5) for x,c in zip(a,p)];hi=[round(8+16*(x-c)/SCALE,5) for x,c in zip(b,p)]
  assert all(-16<=x<y<=32 for x,y in zip(lo,hi)),(name,lo,hi)
  tex[col]='aracaju:item/structure38_'+col
  els.append({'from':lo,'to':hi,'faces':{f:{'texture':'#'+col,'uv':[0,0,16,16]} for f in ('north','south','east','west','up','down')}})
 put(root/'assets/aracaju/models/item'/(name+'.json'),{'ambientocclusion':False,'textures':tex,'elements':els});put(root/'assets/aracaju/items'/(name+'.json'),{'model':{'type':'minecraft:model','model':'aracaju:item/'+name}})
 uid=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v38/'+r['id']);r.update(uuid=str(uid),asset_model=name,scale=[SCALE]*3)
 e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid.bytes),'Pos':T(9,(6,p)),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v38','structure38_object','structure38_'+r['site']])),'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.3),'width':T(5,9.),'height':T(5,9.),'shadow_radius':T(5,0.),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:'+name)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[SCALE]*3)),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
 return e
RETIRE={'v12_palacio':651,'v13_palacio':78,'historic37_palacio':35,'historic37_salvador':115}
def replace_entities(world,root,work,records,z,changed):
 modelroot=work/'assets';tex=modelroot/'assets/aracaju/textures/item';tex.mkdir(parents=True,exist_ok=True)
 for k,c in PALETTE.items():
  im=Image.new('RGB',(16,16));r=random.Random('structure38'+k);im.putdata([tuple(max(0,min(255,j+r.randint(-3,3))) for j in c) for _ in range(256)]);im.save(tex/f'structure38_{k}.png')
 groups=collections.defaultdict(list)
 for r in records:
  e=entity_model(r,modelroot);x,y,zz=r['pos'];groups[math.floor(x/16),math.floor(zz/16)].append(e)
 candidates=set(groups)
 for site in ('palacio','salvador'):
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
 audit=json.loads((work/'audit.json').read_text());buildings={'palacio':palace(5885,5923,-11020,-10993,-1575),'salvador':church(5930,5942,-11191,-11167,-1573)}
 plan={};sites={};before={};tests=[];arrivals={}
 for k,b in buildings.items():
  # Confirm that the input saved blocks and old model audit are the identical previously inspected base.
  v,n,e=extract(world,BOUNDS[k]);data=np.load(work/(k+'.npz'));assert np.array_equal(v,data['v']) and list(n)==list(data['names']),k
  if k=='palacio':
   poly=Polygon(audit[k]['mapped_outline']);raster={(x,zz) for x in range(b.x0,b.x1) for zz in range(b.z0,b.z1)}
   assert all(poly.covers(Point(x+.5,zz+.5)) for x,zz in raster)
   extra={(x,-11021) for x in range(b.x0,b.x1)}
  else:extra={(x,-11167) for x in range(b.x0,b.x1)}
  cols={(x,zz) for x in range(b.x0,b.x1) for zz in range(b.z0,b.z1)}
  old={};g=b.ground
  for x,zz in cols|extra:
   for y in range(g,g+35):
    q=world.get(x,y,zz)
    if (x,zz) in cols and q not in AIR:old[x,y,zz]=q
    if y>g and q not in AIR:plan[x,y,zz]=('air',{})
  # Back row of old generic palace had a foundation, leave that ground undisturbed.
  plan.update(b.blocks);before[k]=old
  sites[k]={'name':LABELS[k],'native_bounds':[b.x0,b.x1,b.z0,b.z1],'ground_y':g,'footprint_cells':len(cols),'old_shell_extra_row':sorted(extra),'native_design_cells':len(b.blocks),'mapped_footprint' if k=='palacio' else 'inferred_footprint':audit[k].get('mapped_outline',audit[k].get('inferred_saved_shell')),'ports':b.ports}
  for p in b.tests:tests.append({**p,'site':k})
  x=b.x0+b.w//2-1;zz=b.z1+2
  arrivals[k]=[x+.5,g+1,zz+.5]
 new=New(world,plan)
 for k,b in buildings.items():
  for port in b.ports:
   x,y,zz=port['outside'];xx,yy,Z=port['inside'];assert (x,y)==(xx,yy)
   for t in range(Z,zz+1):
    assert (new.get(x,y,t) in AIR|{'red_carpet'} and new.get(x,y+1,t) in AIR and new.get(x,y-1,t) not in AIR),(k,port,t,new.get(x,y,t),new.get(x,y+1,t))
   sites[k].setdefault('verified_clear_portals',[]).append(port['label'])
  X,Y,Z=map(math.floor,arrivals[k]);assert new.get(X,Y-1,Z) not in AIR and all(new.get(X,Y+d,Z) in AIR for d in (0,1,2))
  sites[k]['arrival']=arrivals[k]
  tests.extend({'site':k,'label':f'arrival {d}','pos':[X,Y+d,Z]} for d in (-1,0,1))
  # True stair landing and accessible foot/head room per step.
  if k=='palacio':
   for j in range(7):
    x,y,zz=b.world(b.w//2,1+j,10+j)
    assert new.get(x,y,zz)=='quartz_stairs' and new.get(x,y+1,zz) in AIR and new.get(x,y+2,zz) in AIR,(j,new.get(x,y+1,zz),new.get(x,y+2,zz))
   sites[k]['verified_native_stair_steps']=7
 records=[]
 for k,b in buildings.items():
  r=details(k,b,new);records+=r;sites[k]['new_relief_models']=len(r);sites[k]['new_relief_cuboids']=sum(len(s['parts']) for s in r)
  after={(x,y,zz):new.get(x,y,zz) for x in range(b.x0,b.x1) for zz in range(b.z0,b.z1) for y in range(b.ground,b.ground+35) if new.get(x,y,zz) not in AIR}
  p=overlay/'previews'/f'Aracaju_v3.8_{k}_reconstruction.png';p.parent.mkdir(parents=True,exist_ok=True);render(p,b,before[k],after,r,LABELS[k])
 for t in tests:t['expected']=new.get(*t['pos'])
 ts,be,changed=verify_terrain(world,root,plan);es,retired=replace_entities(world,root,work,records,z,changed)
 assert ts['changed_voxels']>5000 and len(records)>50
 # Existing historic tour keeps all six entries, just correct the two actual arrivals.
 oldpath='datapacks/aracaju_centro_historico/data/centro/function/goto.mcfunction';txt=z.read(PREFIX+oldpath).decode();tour37=json.loads(z.read('historic_validation.json'))['tour_destinations']
 lines=txt.splitlines()
 for k,p in arrivals.items():
  i=next(i for i,t in enumerate(tour37,1) if t['site']==k);find=[j for j,s in enumerate(lines) if f'matches {i} run tp' in s];assert len(find)==1
  x,y,zz=p;lines[find[0]]=f'execute if score @s centro37_goto matches {i} run tp @s {x} {y} {zz} 180 0'
 put(root/oldpath,'\n'.join(lines)+'\n')
 path='datapacks/aracaju_centro_historico/data/centro/function/tour.mcfunction';m=z.read(PREFIX+path).decode().replace('CENTRO HISTÓRICO 3.7','CENTRO HISTÓRICO 3.8');put(root/path,m)
 path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';put(root/path,z.read(PREFIX+path).decode().replace('Centro Histórico v3.7','Centro Histórico v3.8'))
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Architectural Reconstruction v3.8.0');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 report={'verified_stats':{**ts,**es,'rebuilt_native_landmarks':2,'verified_clear_portals':sum(len(s['ports']) for s in sites.values())},'sites':sites,'test_samples':tests,'relief_samples':[max((r for r in records if r['site']==k),key=lambda q:len(q['parts'])) for k in buildings],'limitations':['Palácio outline is mapped 1:1; its façade height, rear elevations and internal layout are reference-based approximations, not measured construction plans.','São Salvador uses a mapped point and audited portion of an existing generic shell; adjacent northern volume retained, as the exact surveyed footprint is unavailable. Interior, tower height and church widths are inferred. Belfry is not accessible.','Former palace foreground decorations were misplaced; historic display NBT retired and archived, not the existing square terrain.','Offline geometry renders, not Minecraft client screenshots. The server verifies actual block/entity loading, not client visual appearance.']}
 put(work/'reconstruction_validation.json',report);put(overlay/'reconstruction_validation.json',report)
 put(work/'reconstruction_ornaments.json',records);put(overlay/'reconstruction_ornaments.json',records)
 with gzip.open(overlay/'reconstruction_retired_nbt.json.gz','wt') as f:json.dump({'encoding':'base64 NBT compound payload','removed_display_entities':retired,'removed_block_entities':be},f)
 shutil.copyfile(overlay/'reconstruction_retired_nbt.json.gz',work/'reconstruction_retired_nbt.json.gz')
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
  assert terrain+len(changed_terrain)==1432 and len(changed_terrain)==json.loads((work/'reconstruction_validation.json').read_text())['verified_stats']['changed_terrain_regions']
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain,'changed_terrain_regions':changed_terrain,'previous_resource_entries_preserved':True}
 assert report['bytes']<2_000_000_000;put(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)
