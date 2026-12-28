from pathlib import Path
import shutil,zipfile,subprocess,hashlib
P=Path(__file__).resolve().parent;over=P/'overlay';shared=Path('/workspace/shared')
base=shared/'Aracaju_Ultimate_Living_Traffic_v2.5.zip';out=shared/'Aracaju_Ultimate_City_Life_v2.6.zip'
files=[p.relative_to(over).as_posix() for p in sorted(over.rglob('*')) if p.is_file()]
assert not any('/region/' in x for x in files)
shutil.copyfile(base,out)
print('Overlaying',len(files),'new/changed files...',flush=True)
subprocess.run(['zip','-q','-1','-u',str(out),*files],cwd=over,check=True)
print('Testing complete archive CRC...',flush=True)
with zipfile.ZipFile(base) as old,zipfile.ZipFile(out) as new:
 assert new.testzip() is None
 oldentries={i.filename:i for i in old.infolist() if not i.is_dir()}
 newentries={i.filename:i for i in new.infolist() if not i.is_dir()}
 assert oldentries.keys()<=newentries.keys()
 preserved=0;regions=0
 for name,i in oldentries.items():
  if name not in files:
   j=newentries[name];assert (i.CRC,i.file_size)==(j.CRC,j.file_size),name;preserved+=1
  if '/region/' in name and name.endswith('.mca'):
   j=newentries[name];assert (i.CRC,i.file_size)==(j.CRC,j.file_size),name;regions+=1
 for name in files:assert new.read(name)==(over/name).read_bytes(),name
 print('Verified',preserved,'unchanged original files;',regions,'terrain region files unchanged.',flush=True)
with out.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
(P/'release_sha256.txt').write_text(sha+'  '+out.name+'\n')
print(out.name,out.stat().st_size,sha,flush=True)
for nm in ('Aracaju_v2.6_city_network.png','Aracaju_v2.6_icone_street.png'):
 p=over/'previews'/nm
 if p.exists():shutil.copyfile(p,shared/nm)
