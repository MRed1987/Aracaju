"""Assemble full save after independent verification and data-backed audit."""
import sys,zipfile,hashlib,os,shutil,json,re,gzip,subprocess
from pathlib import Path
from prepare import sha,BASE_SHA,PREFIX
from geodata import Survey
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v2.4'))
from nbt import *
OUT='Aracaju_Architectural_Realism_v3.0.0.zip'
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def stats(p):
 s=p.read_text().splitlines()[-1];assert s.startswith('FINAL '),s
 return {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',s)}
def make(base,work):
 work=Path(work);overlay=work/'overlay';root=overlay/PREFIX;dest=root/'region';dest.mkdir(parents=True,exist_ok=True)
 b=stats(work/'architecture.log');v=stats(work/'verify.log');g=json.loads((work/'geodata_validation.json').read_text())
 assert b['errors']==v['errors']==0 and b['chunks']==v['chunks']==1391718 and v['regions']==1432
 assert b['protected']==v['protected'] and b['changed_chunks']==v['changed_chunks'] and b['windows']==v['windows'] and b['sills']+b['cornices']==v['trims'] and b['roofs']==v['roofs']
 assert b['windows']+b['sills']+b['cornices']+b['roofs']>0 and g['projection_verified_against_all_saved_area_bounds']
 for p in (work/'built').glob('*.mca'):os.link(p,dest/p.name)
 for p in (work/'geographic').glob('*.mca'):
  (dest/p.name).unlink(missing_ok=True);os.link(p,dest/p.name)
 rows=[list(map(int,l.split())) for l in (work/'built/regional_audit.tsv').read_text().splitlines()]
 density={(r[0],r[1]):sum(r[7:11]) for r in rows};samples=[]
 for line in (work/'built/samples.tsv').read_text().splitlines():
  x,y,z,d,old,new,kind=line.split();x,y,z,d=map(int,(x,y,z,d))
  samples.append({'pos':[x,y,z],'direction':d,'before':old,'block':new,'kind':kind})
 final=Survey(work/'source',dest);old=Survey(work/'source')
 # Preserve actual selection, excluding any generic sample superseded by a
 # source-backed material edit. Representative checks across distinct types.
 marks=[]
 for kind in ('window','sill','cornice','roof'):
  for s in sorted((s for s in samples if s['kind']==kind),key=lambda s:-density.get((s['pos'][0]//512,s['pos'][2]//512),0)):
   x,y,z=s['pos']
   if final.safeget(x,y,z)==s['block'] and old.safeget(x,y,z)==s['before']:marks.append(s);break
 for s in g['samples']:
  if not any(a['kind']==s['kind'] for a in marks) and final.safeget(*s['pos'])==s['block']:marks.append(s)
 assert marks and any(s['kind'] in {'window','sill','cornice','roof'} for s in marks)
 # Aerial/street-level comparisons from dense, geographically distinct changed areas.
 selected=[]
 for s in sorted(samples,key=lambda s:(-density.get((s['pos'][0]//512,s['pos'][2]//512),0),s['kind']!='window')):
  x,y,z=s['pos']
  if selected and any((x-t['pos'][0])**2+(z-t['pos'][2])**2<400**2 for t in selected):continue
  if final.safeget(x,y,z)!=s['block']:continue
  selected.append(s)
  if len(selected)>=3:break
 assert selected
 with zipfile.ZipFile(base) as archive:
  n,d=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Architectural Realism v3.0.0');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
  # Keep old navigation menu and add a separate vanilla architecture menu.
  packs=get(get(d,'Data'),'DataPacks');enabled=listv(packs,'Enabled')
  if 'file/architecture' not in enabled:enabled.append('file/architecture')
  (root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
  pack=root/'datapacks/architecture';write(pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju architecture survey viewpoints'}})
  fn=pack/'data/architecture/function';fn.mkdir(parents=True,exist_ok=True)
  menu=[{'text':'ARACAJU — Arquitetura\n','color':'gold','bold':True}]
  for i,s in enumerate(selected,1):
   x,y,z=s['pos'];top=final.surf(x,z)[0];name=f'view_{i}'
   (fn/(name+'.mcfunction')).write_text(f'gamemode spectator @s\ntp @s {x+.5} {top+15} {z+.5} 0 42\n')
   menu.append({'text':f'Vista {i} / {x}, {z}\n','color':'aqua','clickEvent':{'action':'run_command','value':'/function architecture:'+name}})
  (fn/'tour.mcfunction').write_text('tellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n')
  for fn in ('README_EN.txt','LAES-MIG.txt'):
   if fn in archive.namelist():
    txt=archive.read(fn).decode('utf-8-sig')
    (overlay/fn).write_text('ARACAJU 1:1 — ARCHITECTURAL REALISM v3.0.0\nUse /function architecture:tour for the new spectator viewpoints. Real OSM tag audit and conservative exterior block refinements. Heights are assessed, not silently rescaled; non-mapped detail is inferred. No mods.\n\n'+txt)
 old.reset();final.reset()
 from preview import render
 render(old,final,selected,work,overlay,rows,work/'geographic_building_audit.csv')
 report={'version':'v3.0.0','baseline_sha256':BASE_SHA,'world_chunks':b['chunks'],'world_regions':v['regions'],'architecture_build':b,'independent_verification':v,'geographic_audit':g,'protection':json.loads((work/'protection.json').read_text()),'terrain_region_files_replaced':len(list(dest.glob('*.mca'))),'test_samples':marks,'preview_locations':selected,'client_graphics_and_fps_tested':False,'height_geometry_changes':0}
 write(overlay/'architecture_validation.json',report);write(work/'architecture_validation.json',report)
 for name in ('geodata_validation.json','geographic_building_audit.csv'):
  shutil.copyfile(work/name,overlay/name)
 shutil.copyfile(work/'built/regional_audit.tsv',overlay/'architecture_region_audit.tsv')
 shutil.copyfile(work/'osm_architecture.json',overlay/'osm_architecture.json')
 (overlay/'OSM_ARCHITECTURE_LICENSE.txt').write_text('© OpenStreetMap contributors. Source architectural tags and geographic building audit are distributed under the Open Database License (ODbL) 1.0. https://www.openstreetmap.org/copyright and https://opendatacommons.org/licenses/odbl/1-0/ . See osm_architecture.json for retrieval provenance and original tags. No survey accuracy is implied.\n')
 print('ARCHITECTURE VERIFIED',json.dumps(report,ensure_ascii=False),flush=True)
def package(base,work):
 work=Path(work);overlay=work/'overlay';out=work/OUT
 shutil.rmtree(work/'source',ignore_errors=True)
 names=[p.relative_to(overlay).as_posix() for p in sorted(overlay.rglob('*')) if p.is_file()]
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*names],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()};assert old.keys()<=new.keys()
  unchanged=entities=terrain=0
  for n,i in old.items():
   if n not in names:assert (i.CRC,i.file_size)==(new[n].CRC,new[n].file_size),n;unchanged+=1
   if n.startswith(PREFIX+'entities/') and n.endswith('.mca'):assert n not in names;entities+=1
   if n.startswith(PREFIX+'region/') and n.endswith('.mca'):terrain+=1
  assert terrain==1432
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_entity_regions':entities,'all_original_terrain_regions':terrain}
 assert report['bytes']<2_000_000_000;write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':globals()[sys.argv[1]](Path(sys.argv[2]),Path(sys.argv[3]))
