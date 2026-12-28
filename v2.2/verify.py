from pathlib import Path
import zipfile,zlib,struct,json
P=Path('package')
V=json.load(open('market_validation.json'));changes=set(V['affected_files'])
prefix='saves/Aracaju Ultimate/'
checked=0;locations=0
with zipfile.ZipFile('Aracaju_Ultimate_Coast_v2.1.zip') as f:
 for i in f.infolist():
  if not i.filename.endswith('.mca'):continue
  p=P/i.filename
  assert p.is_file()
  rel=i.filename.removeprefix(prefix)
  if rel in changes:
   with f.open(i) as h:a=h.read(4096)
   with p.open('rb') as h:b=h.read(4096)
   if rel.startswith('region/'):
    assert all(bool(struct.unpack_from('>I',a,j)[0])==bool(struct.unpack_from('>I',b,j)[0]) for j in range(0,4096,4))
    locations+=sum(bool(struct.unpack_from('>I',b,j)[0]) for j in range(0,4096,4))
  else:
   crc=0
   with p.open('rb') as h:
    while data:=h.read(4*1024*1024):crc=zlib.crc32(data,crc)
   assert crc==i.CRC and p.stat().st_size==i.file_size,rel
   checked+=1
V['unchanged_mca_files_crc_verified']=checked;V['changed_region_locations_verified']=locations
Path('market_validation.json').write_text(json.dumps(V,indent=2));p=P/'validation.json';v=json.loads(p.read_text());v['v2.2']=V;p.write_text(json.dumps(v,indent=2))
print('Verified',checked,'untouched region/entity files and',locations,'locations within changed terrain region files')
