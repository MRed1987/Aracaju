from pathlib import Path
import zipfile,zlib,hashlib,subprocess,shutil,json
p=Path('package');base=zipfile.ZipFile('base.zip');b={x.filename:x for x in base.infolist() if not x.is_dir()}
# Compare bytes of all terrain/entity files and metadata; package uses original compressed entries for unchanged files.
changed=[];unchanged_mca=0;changed_mca=[]
for f in sorted(p.rglob('*')):
 if not f.is_file():continue
 name=f.relative_to(p).as_posix()
 # Omits the older draft aisle render (final corrected-sign detail image supersedes it).
 if name=='previews/Aracaju_v2.3_Antonio_craft.png':continue
 old=b.get(name)
 crc=0
 with f.open('rb') as fp:
  for data in iter(lambda:fp.read(1024*1024),b''):crc=zlib.crc32(data,crc)
 if old and old.CRC==crc and old.file_size==f.stat().st_size:
  if name.endswith('.mca'):unchanged_mca+=1
 else:
  changed.append(name)
  if name.endswith('.mca'):changed_mca.append(name)
assert sorted(changed_mca)==['saves/Aracaju Ultimate/entities/r.11.-23.mca','saves/Aracaju Ultimate/region/r.11.-23.mca'],changed_mca
# Final verification metadata.
V=json.loads(Path('antonio_validation.json').read_text());V.update({'unchanged_mca_files_crc_verified':unchanged_mca,'changed_mca_files':changed_mca,'text_display_orientation_corrected':True,'preview_images':['Aracaju_v2.3_Antonio_aerial.png','Aracaju_v2.3_Antonio_courtyard.png','Aracaju_v2.3_Antonio_craft_detail.png']})
Path('antonio_validation.json').write_text(json.dumps(V,indent=2));(p/'antonio_validation.json').write_text(json.dumps(V,indent=2))
if 'antonio_validation.json' not in changed:changed.append('antonio_validation.json')
assert all((p/'previews'/f).exists() for f in V['preview_images'])
print('Unchanged MCA files',unchanged_mca,'Changed files',changed,flush=True)
out=Path('/workspace/shared/Aracaju_Ultimate_Antonio_Franco_v2.3.zip')
shutil.copyfile('base.zip',out)
subprocess.run(['zip','-q','-u',str(out),*changed],cwd=p,check=True)
with zipfile.ZipFile(out) as new:
 assert new.testzip() is None
 newnames={x.filename for x in new.infolist() if not x.is_dir()}
 assert set(b)<=newnames
 for f,old in b.items():
  if f not in changed: assert (new.getinfo(f).CRC,new.getinfo(f).file_size)==(old.CRC,old.file_size)
 for f in changed:
  actual=new.read(f);assert actual==(p/f).read_bytes(),f
print('Full ZIP integrity verified!',out.stat().st_size,flush=True)
with out.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
print('SHA256',sha,flush=True)
for nm in V['preview_images']:shutil.copyfile(p/'previews'/nm,Path('/workspace/shared')/nm)
Path('release_sha256.txt').write_text(sha+'  '+out.name+'\n')
