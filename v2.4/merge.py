"""Merge verified generic pass with separately executed protected-landmark edits."""
from nbt import *
import zipfile,json,csv,shutil,re
P=Path('package');W=World(P/'saves/Aracaju Ultimate');V=json.loads(Path('manual_validation.json').read_text())
build={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',Path('build.log').read_text().splitlines()[-1])}
verify={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',Path('verify.log').read_text().splitlines()[-1])}
assert build['errors']==verify['errors']==0 and verify['chunks']==1391718 and build['changes']==verify['changed'] and verify['edits']==build['furniture']+build['carpets']+build['lights']+build['ladder_blocks']
assert verify['ladder_floor_replacements']==build['ladder_links']
protected={tuple(map(int,l.split())) for l in Path('protected_chunks.txt').read_text().splitlines()}
B=zipfile.ZipFile('base.zip');basefiles={x.filename:x for x in B.infolist()}
def reg(p):
 m=re.match(r'r\.(-?\d+)\.(-?\d+)\.mca',p.name);return int(m[1]),int(m[2])
def chunks_file(path):
 b=path.read_bytes();result={}
 for i in range(1024):
  loc=struct.unpack_from('>I',b,4*i)[0]
  if loc:
   off=(loc>>8)*4096;n=struct.unpack_from('>I',b,off)[0];result[i]=b[off:off+n+4]
 return result
def raw(stream):
 if not stream:return None
 return zlib.decompress(stream[5:]) if stream[4]==2 else gzip.decompress(stream[5:]) if stream[4]==1 else stream[5:]
def write_raw_region(path,base,up):
 # Byte-for-byte preservation of original compressed streams in all untouched chunks.
 old=path.read_bytes();header=bytearray(old[:8192]);new=bytearray(header)
 for i in range(1024):
  stream=up.get(i,base.get(i))
  if stream is None:continue
  sectors=(len(stream)+4095)//4096
  struct.pack_into('>I',header,4*i,(len(new)//4096<<8)|sectors);new.extend(stream);new.extend(bytes(sectors*4096-len(stream)))
 new[:8192]=header;path.write_bytes(new)
 assert chunks_file(path)==(base|up)
manual_changed=collections.Counter();manual_entity_ids=[]
changed_mca=set()
for name in V['manual_regions']:
 path=W.root/name;kind=Path(name).parent.name;rx,rz=reg(path)
 old=Path('original_manual')/path.name if kind=='region' else Path('original_manual')/('entities_'+path.name)
 if kind=='entities':
  f='saves/Aracaju Ultimate/'+name
  if f in basefiles:old.write_bytes(B.read(f))
  else:old.write_bytes(bytes(8192))
 a=chunks_file(old);b=chunks_file(path);changes={i:s for i,s in b.items() if a.get(i)!=s}
 if kind=='region':
  assert a.keys()==b.keys()
  for i,s in changes.items():assert (rx*32+i%32,rz*32+i//32) in protected,(name,i)
  generic=Path('built')/path.name
  if generic.exists():
   c=chunks_file(generic)
   assert all(c.get(i)==a.get(i) for i in changes)
   write_raw_region(path,c,changes)
   generic.unlink()
 else:
  assert a.keys()<=b.keys()
  for i,s in changes.items():
   A0=listv(Reader(raw(a.get(i))).root()[1],'Entities') if i in a else []
   A1=listv(Reader(raw(s)).root()[1],'Entities')
   new=[e for e in A1 if 'aracaju_v24' in listv(e,'Tags')]
   assert A0==[e for e in A1 if 'aracaju_v24' not in listv(e,'Tags')]
   manual_entity_ids.extend(get(e,'UUID') for e in new)
 manual_changed[kind]+=len(changes);changed_mca.add('saves/Aracaju Ultimate/'+name)
assert len(manual_entity_ids)==len(set(manual_entity_ids))==V['new_displays']
for p in Path('built').glob('*.mca'):
 q=W.root/'region'/p.name;os.replace(p,q);changed_mca.add('saves/Aracaju Ultimate/region/'+p.name)
V['actual_manual_terrain_chunks']=manual_changed['region'];V['actual_manual_entity_chunks']=manual_changed['entities'];V['generic_build']=build;V['generic_verification']=verify;V['changed_mca_files']=sorted(changed_mca);V['base_sha256']='e601fb5b8f2a6d6d6035766cee8c085b8b8bae17d4ad85feacc647f549d4b43c'
# Update world title only. Keep all datapacks and other original metadata.
level=W.root/'level.dat';n,a=Reader(gzip.decompress(level.read_bytes())).root();get(a,'Data')['LevelName']=T(8,'Aracaju 1:1 — Ultimate Living City Edition');level.write_bytes(gzip.compress(encode(n,a)))
D=W.root/'datapacks/aracaju_explorer/data/aracaju/function'
menu=D/'tour.mcfunction';items=json.loads(menu.read_text().strip()[len('tellraw @s '):])
tours={
'aruana_sollo':('Aruanã — salão inspirado no Sollo',90,0),'aruana_guestroom_11':('Aruanã — quarto ilustrativo A',0,0),'aruana_guestroom_13':('Aruanã — quarto ilustrativo B',0,0),'aruana_guestroom_18':('Aruanã — quarto ilustrativo C',0,0),'pitu_sala':('Pitú — salão e decoração',0,0),'icone_lounge':('Ícone — interior fictício',90,0),'icone_upper_lounge':('Ícone — andar fictício superior',90,0)}
# A few geographically distributed interior examples from the actual city pass.
samples=[tuple(map(int,l.split())) for l in Path('built/samples.tsv').read_text().splitlines()]
for k,(tx,tz) in enumerate([(5400,-11000),(6000,-4000),(3500,-7000)],1):
 for x,y,z,area,f in sorted(samples,key=lambda r:(r[0]-tx)**2+(r[2]-tz)**2-20*r[4]):
  if W.get(x,y,z) in AIR and W.get(x,y+1,z) in AIR and W.get(x,y-1,z) not in AIR:
   name=f'interior_example_{k}';V['arrivals'][name]=[x+.5,y,z+.5];tours[name]=(f'Interior urbano — exemplo {k}',0,0);break
land=P/'Landmarks.csv';rows=list(csv.reader(land.open(encoding='utf-8-sig')))
for k,(label,yaw,pitch) in tours.items():
 x,y,z=V['arrivals'][k];a,b=math.floor(x),math.floor(z)
 assert W.get(a,y,b) in AIR and W.get(a,y+1,b) in AIR and W.get(a,y-1,b) not in AIR,(k,x,y,z)
 cmd=f'tp @s {x:g} {y} {z:g} {yaw} {pitch}'
 (D/'tour'/f'{k}.mcfunction').write_text('# Block clearance verified in saved world.\n'+cmd+'\ntellraw @s '+json.dumps({'text':label,'color':'aqua'},ensure_ascii=False)+'\n')
 items.insert(-3,{'text':label+'\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':'/function aracaju:tour/'+k},'hoverEvent':{'action':'show_text','contents':{'text':label}}})
 rows.append([label,k,a,b,x,y,z])
menu.write_text('tellraw @s '+json.dumps(items,ensure_ascii=False)+'\n')
with land.open('w',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
V['tour_destinations']=len(rows)-1
V['generic_unchanged_protected_chunks']=verify['protected']
Path('living_city_validation.json').write_text(json.dumps(V,indent=2));(P/'living_city_validation.json').write_text(json.dumps(V,indent=2))
for name in ['README_EN.txt','LAES-MIG.txt']:
 f=P/name;old=f.read_text()
 if name=='LAES-MIG.txt':
  intro=f"""ARACAJU 1:1 — ULTIMATE LIVING CITY EDITION v2.4.0
Komplet Minecraft Java Edition 1.21.4-verden. Udpak, flyt saves/Aracaju Ultimate til Minecrafts saves-mappe. Behold arnis_tall-datapakken. Alle tidligere bydele er bevaret.
NYT: Alle 1.391.718 terrænchunks gennemgået. {build['rooms']:,} kvalificerede indendørs etageområder er indrettet med {build['furniture']:,} møbelblokke, {build['carpets']:,} tæppeblokke, {build['lights']:,} lysblokke, {build['ladder_links']:,} nye etageforbindelser. {verify['edits']:,} ændrede blokke i den automatiske proces. 7.666 beskyttede chunks blev ikke ændret af denne proces. Håndindretning med {V['new_displays']:,} nye block displays ved Aruanã, Pitú og Ícone. Ícones 24 indrettede tårnetager er fiktive; de er ikke opmålt eller baseret på private plantegninger. To indvendige stiger forbinder tårnenes respektive 12 etager. /function aracaju:tour giver {V['tour_destinations']} destinationer.
Interiører er fortolkninger; ikke hvert rum eller alle bygninger er indrettet. Små eller usikre rum, åbne etageområder og beskyttede seværdigheder er udeladt af det automatiske trin. Ingen klienttest; offline-renderinger illustrerer gemt geometri, ikke spilskærmbilleder.
\n"""
 else:
  intro=f"""ARACAJU 1:1 — ULTIMATE LIVING CITY EDITION v2.4.0
Complete Minecraft Java Edition 1.21.4 standalone save. Keep bundled arnis_tall datapack.
New: full-city indoor pass, {build['rooms']:,} qualifying indoor floor areas furnished, {verify['edits']:,} verified modified blocks. {build['ladder_links']:,} new connections via ladders. {V['new_displays']:,} additional detailed block displays for Aruanã, Pitú and fictional Ícone tower interiors (24 floor areas, two shafts). /function aracaju:tour has {V['tour_destinations']} destinations. All previous areas retained.
This is a procedural interpretation, not a measured interior survey. Not every building/room is furnished; uncertain, small, open or protected areas are skipped. Minecraft client testing has not been performed. Preview renders show saved geometry, not client screenshots. See living_city_validation.json.
\n"""
 f.write_text(intro+old)
print('Merged',len(changed_mca),'MCA files; manual',manual_changed,'new unique displays',len(manual_entity_ids),'tours',V['tour_destinations'],flush=True)
