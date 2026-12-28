"""Audit outputs, create navigable scene samples and a standalone ZIP."""
from pathlib import Path
import argparse,sys,zipfile,shutil,re,json,gzip,math,subprocess,hashlib,os
from prepare import sha,BASE_SHA,PREFIX
from preview import Saved,render
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
OUT='Aracaju_Ultimate_Citywide_Renewal_v2.8.zip'
def stats(path):
 s=path.read_text().splitlines()[-1];assert s.startswith('FINAL '),s
 return {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',s)}
def select(src,built):
 w=Saved(src,built);candidates=[]
 for l in (built/'visits.tsv').read_text().splitlines():
  x,y,z,area,added,theme=l.split();x,y,z,area,added=map(int,(x,y,z,area,added))
  candidates.append({'x':x,'y':y,'z':z,'area':area,'added':added,'theme':theme})
 chosen=[]
 # A diversity of room types and geographically dispersed examples.
 for theme in ('living','kitchen','bedroom','office','shop','washroom'):
  order=sorted([v for v in candidates if v['theme']==theme],key=lambda v:(-v['added'],abs(v['area']-70),v['x'],v['z']))
  for v in order:
   x,y,z=(v[k] for k in ('x','y','z'))
   if any((v['x']-a['x'])**2+(v['z']-a['z'])**2<450**2 for a in chosen):continue
   if w.get(x,y,z) not in AIR or w.get(x,y+1,z) not in AIR or w.get(x,y-1,z) in AIR:continue
   chosen.append(v);break
 assert len(chosen)>=1
 return chosen
def make(base,work):
 work=Path(work);src=work/'source';built=work/'built';overlay=work/'overlay';overlay.mkdir(exist_ok=True)
 b=stats(work/'build.log');v=stats(work/'verify.log')
 assert b['errors']==v['errors']==0 and b['scanned']==v['chunks']==1391718 and v['regions']==1432,(b,v)
 assert b['protected']==v['protected'] and b['areas']==b['furnished_after']+b['empty_after'] and b['areas']==b['empty_before']+b['existing']
 for k in ('furniture','accents','lights','windows','roofs','changed_chunks'):assert b[k]==v[k],k
 assert b['furniture']>0 and b['newly_enhanced']>0 and b['empty_before']>=b['empty_after']
 assert sha(base)==BASE_SHA
 chosen=select(src,built)
 report={'version':'v2.8.0','baseline_sha256':BASE_SHA,'world_chunks':v['chunks'],'world_regions':v['regions'],'build':b,'independent_verification':v,'protection':json.loads((work/'protection.json').read_text()),'visits':chosen,'client_rendering_tested':False}
 samples=[l.split() for l in (built/'samples.tsv').read_text().splitlines()]
 marks=[]
 for kind in ('furniture','accent','light','window','roof'):
  s=next((x for x in samples if x[-1]==kind),None)
  if s:marks.append({'pos':[int(q) for q in s[:3]],'block':s[3],'kind':s[4]})
 report['test_samples']=marks
 p=overlay/'saves/Aracaju Ultimate';p.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(base) as z:
  n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Citywide Renewal Edition v2.8')
  (p/'level.dat').write_bytes(gzip.compress(encode(n,d)))
  f=Path('datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction');txt=z.read(PREFIX+f.as_posix()).decode();prefix,body=txt.split('tellraw @s ',1);items=json.loads(body)
  for i,a in enumerate(chosen,1):
   fid=f'renew_{i}';name=f'Interior renovado / {a["theme"].title()} {i}'
   items.insert(-3,{'text':name+'\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':'/function aracaju:tour/'+fid}})
   dst=p/f.parent/'tour'/f'{fid}.mcfunction';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(f'tp @s {a["x"]+.5} {a["y"]} {a["z"]+.5} 0 0\n')
  dst=p/f;dst.write_text(prefix+'tellraw @s '+json.dumps(items,ensure_ascii=False,separators=(',',':'))+'\n')
  for fn in ('README_EN.txt','LAES-MIG.txt'):
   old=z.read(fn).decode('utf-8-sig')
   intro=f'ARACAJU 1:1 — CITYWIDE RENEWAL EDITION v2.8.0\nMinecraft Java Edition 1.21.4. No mods. See renewal_validation.json for the full-city audit. {b["furniture"]:,} new furniture blocks, {b["lights"]:,} lights, {b["windows"]:,} inferred windows, {b["roofs"]:,} same-colour roof material replacements. Interior layouts and inferred glazing are not a measured survey. All earlier landmarks and live systems remain.\n\n'
   (overlay/fn).write_text(intro+old)
 render(work,src,built,chosen,overlay/'previews')
 report['regions_changed']=b['changed_regions']
 (overlay/'renewal_validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
 shutil.copyfile(built/'regional_audit.tsv',overlay/'renewal_region_audit.tsv')
 # Hardlink to avoid copying large MCA files. The original source is not edited.
 (p/'region').mkdir(exist_ok=True)
 for f in built.glob('*.mca'):os.link(f,p/'region'/f.name)
 assert len(list((p/'region').glob('*.mca')))==b['changed_regions']
 # No entity, resource pack or previous animation file is edited.
 # Server fixture is prepared before deleting the base terrain extraction.
 print('WORLD AUDIT',json.dumps(report,ensure_ascii=False),flush=True)
 return report
def package(base,work):
 work=Path(work);overlay=work/'overlay';out=work/OUT
 source=work/'source'
 if source.exists():shutil.rmtree(source)
 files=[p.relative_to(overlay).as_posix() for p in sorted(overlay.rglob('*')) if p.is_file()]
 shutil.copyfile(base,out)
 subprocess.run(['zip','-q','-6',str(out.resolve()),*files],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as old,zipfile.ZipFile(out) as new:
  assert new.testzip() is None
  a={i.filename:i for i in old.infolist() if not i.is_dir()};b={i.filename:i for i in new.infolist() if not i.is_dir()}
  assert a.keys()<=b.keys();unchanged=0;entities=0;terrain=set()
  for name,i in a.items():
   if name not in files:assert (i.CRC,i.file_size)==(b[name].CRC,b[name].file_size),name;unchanged+=1
   if '/entities/' in name and name.endswith('.mca'):assert name not in files;entities+=1
   if '/region/' in name and name.endswith('.mca'):terrain.add(name)
  assert len(terrain)==1432 and all(n in b for n in terrain)
  for name in files:
   # Stream verification avoids allocating large region files twice.
   with new.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/name),name
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_entity_regions':entities,'original_terrain_regions':len(terrain),'overlay_files':len(files)}
 assert report['bytes']<2_000_000_000,report
 (work/'release_validation.json').write_text(json.dumps(report,indent=2)+'\n');print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('work',type=Path);p.add_argument('--package',action='store_true');a=p.parse_args()
 (package if a.package else make)(a.base,a.work)
