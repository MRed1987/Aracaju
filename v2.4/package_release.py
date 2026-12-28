"""Build the full standalone ZIP, verify each member and all original region positions."""
from pathlib import Path
import zipfile,zlib,hashlib,subprocess,shutil,json
p=Path('package');base=zipfile.ZipFile('base.zip');b={x.filename:x for x in base.infolist() if not x.is_dir()}
V=json.loads(Path('living_city_validation.json').read_text())
out=Path('/workspace/shared/Aracaju_Ultimate_Living_City_v2.4.zip')
def crc(f):
 c=0
 with f.open('rb') as fp:
  for data in iter(lambda:fp.read(1024*1024),b''):c=zlib.crc32(data,c)
 return c
changed=[];unchanged_mca=0;changed_mca=[]
for f in sorted(p.rglob('*')):
 if not f.is_file():continue
 name=f.relative_to(p).as_posix()
 old=b.get(name)
 if old and old.CRC==crc(f) and old.file_size==f.stat().st_size:
  if name.endswith('.mca'):unchanged_mca+=1
 else:
  changed.append(name)
  if name.endswith('.mca'):changed_mca.append(name)
assert sorted(changed_mca)==V['changed_mca_files'],(len(changed_mca),len(V['changed_mca_files']))
V.update({'unchanged_mca_files_crc_verified':unchanged_mca,'changed_mca_file_count':len(changed_mca),'preview_images':sorted(x.name for x in (p/'previews').glob('Aracaju_v2.4_*.png'))})
Path('living_city_validation.json').write_text(json.dumps(V,indent=2));(p/'living_city_validation.json').write_text(json.dumps(V,indent=2))
if 'living_city_validation.json' not in changed:changed.append('living_city_validation.json')
if not out.exists():shutil.copyfile('base.zip',out)
print('Updating full world archive',len(changed),'members;',unchanged_mca,'unchanged MCA files',flush=True)
subprocess.run(['zip','-q','-1','-u',str(out),*changed],cwd=p,check=True)
print('Verifying all ZIP entries...',flush=True)
with zipfile.ZipFile(out) as new:
 assert new.testzip() is None
 newnames={x.filename for x in new.infolist() if not x.is_dir()}
 assert set(b)<=newnames
 for f,old in b.items():
  if f not in changed:assert (new.getinfo(f).CRC,new.getinfo(f).file_size)==(old.CRC,old.file_size)
 for f in changed:
  actual=new.read(f);assert actual==(p/f).read_bytes(),f
print('Full ZIP integrity verified!',out.stat().st_size,flush=True)
with out.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
print('SHA256',sha,flush=True)
for nm in V['preview_images']:shutil.copyfile(p/'previews'/nm,Path('/workspace/shared')/nm)
Path('release_sha256.txt').write_text(sha+'  '+out.name+'\n')
