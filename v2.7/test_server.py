"""Test actual saved chunks on the official 1.21.4 server in a loopback-only fixture."""
from pathlib import Path
import argparse,sys,uuid,os,zipfile,math,hashlib,shutil,gzip,json,subprocess,re,threading,queue,time
from planner import *
P=Path(__file__).resolve().parent
SERVER_SHA='4707d00eb834b446575d89a61a11b5d548d8c001'
def main(base,work,jar):
 if os.getenv('ACCEPT_MOJANG_EULA')!='1':raise SystemExit('Explicit Mojang EULA opt-in required; server test not started.')
 with open(jar,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==SERVER_SHA,'Wrong server JAR'
 work=Path(work);overlay=work/'overlay';root=overlay/'saves/Aracaju Ultimate';test=work/'server_fixture';dest=test/'world';dest.mkdir(parents=True,exist_ok=True)
 plan=json.loads((overlay/'Coast_life_plan.json').read_text())
 samples=[next(r for r in plan['routes'] if r['kind']==k) for k in ('boat','bike','dance')]
 optional=next((r for r in plan['routes'] if r['kind']=='beach_walk'),None)
 if optional:samples.append(optional)
 guest=plan['guests'][0];merchant=plan['merchants'][0]
 locations=[r['entities'][0]['pos'] for r in samples]+[guest['pos'],merchant['pos']]
 n,d=Reader(gzip.open(root/'level.dat').read()).root();data=get(d,'Data');g=get(data,'GameRules');g['spawnChunkRadius']=T(8,'0');g['randomTickSpeed']=T(8,'0')
 pos=locations[0]
 for k,v in zip(('SpawnX','SpawnY','SpawnZ'),pos):data[k]=T(3,math.floor(v))
 with gzip.open(dest/'level.dat','wb') as f:f.write(encode(n,d))
 regions=set()
 for x,y,z in locations:
  for i in range(-4,5):
   for j in range(-4,5):regions.add(((math.floor(x/16)+i)//32,(math.floor(z/16)+j)//32))
 with zipfile.ZipFile(base) as archive:
  prefix='saves/Aracaju Ultimate/'
  names=set(archive.namelist())
  for name in names:
   if not name.startswith(prefix+'datapacks/') or name.endswith('/'):continue
   rel=name[len(prefix):];file=dest/rel;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(archive.read(name))
  shutil.copytree(root/'datapacks',dest/'datapacks',dirs_exist_ok=True)
  for rx,rz in regions:
   for kind in ('region','entities'):
    rel=kind+f'/r.{rx}.{rz}.mca';f=dest/rel;f.parent.mkdir(parents=True,exist_ok=True)
    if (root/rel).exists():shutil.copyfile(root/rel,f)
    elif prefix+rel in names:f.write_bytes(archive.read(prefix+rel))
 (test/'eula.txt').write_text('eula=true\n')
 (test/'server.properties').write_text('level-name=world\nserver-ip=127.0.0.1\nserver-port=25577\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\nview-distance=3\nsimulation-distance=3\nspawn-protection=0\nenable-query=false\nenable-rcon=false\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
 log=(work/'minecraft_server_test.log').open('w',buffering=1)
 proc=subprocess.Popen(['java','-Xms512m','-Xmx5g','-XX:ActiveProcessorCount=4','-jar',str(Path(jar).resolve()),'nogui'],cwd=test,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 q=queue.Queue();lines=[]
 def reader():
  for line in proc.stdout:log.write(line);lines.append(line);q.put(line)
 threading.Thread(target=reader,daemon=True).start()
 def wait(pattern,timeout=60):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   if proc.poll() is not None:raise RuntimeError('server exited '+str(proc.returncode))
   try:line=q.get(timeout=.5)
   except queue.Empty:continue
   if re.search(pattern,line):return line
  raise RuntimeError('timed out '+pattern+'\n'+''.join(lines[-25:]))
 def cmd(s):log.write('TEST CMD > '+s+'\n');proc.stdin.write(s+'\n');proc.stdin.flush()
 def dataof(id,key):
  cmd('data get entity '+id+' '+key)
  return wait('has the following entity data:',45).split('has the following entity data: ',1)[1].strip()
 def getpos(id):
  nums=re.findall(r'([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)d',dataof(id,'Pos'));assert len(nums)==3,nums;return list(map(float,nums))
 def model(id):return dataof(id,'item.components."minecraft:item_model"')
 def dist(a,b):return round(math.dist(a,b),3)
 results={'minecraft_java':'1.21.4','server_jar_sha1':SERVER_SHA,'fixture':'real copied world chunks, loopback-only temporary official server; shipping world not modified','tests':{}}
 try:
  print(wait(r'Done \(',240),flush=True)
  cmd('function coast:pause');print(wait('Running function coast:pause',30),flush=True)
  cmd('function traffic:pause');print(wait('Running function traffic:pause',30),flush=True)
  cmd('datapack list enabled');enabled=wait('enabled',30);assert 'aracaju_coast' in enabled,enabled
  results['tests']['enabled_datapacks']=enabled.strip()
  # The shipping world has no /forceload commands; load only these representative fixture regions.
  for x,y,z in locations:
   X=math.floor(x);Z=math.floor(z);cmd(f'forceload add {X-16} {Z-16} {X+16} {Z+16}')
  time.sleep(11)
  for r in samples:
   e=r['entities'][0];uid=e['uuid'];before=getpos(uid)
   for _ in range(7):cmd(f'execute as {uid} at @s run function coast:route/{r["id"]}')
   after=getpos(uid);m=model(uid);assert dist(before,after)>.35,(r['id'],before,after)
   expected='aracaju:'+(r['model'] if r['model'].startswith('city_') else 'coast_'+r['model'])
   assert expected[:-1] in m if r['kind'] in ('bike','dance','beach_walk') else expected in m,(expected,m)
   results['tests'][r['kind']]={'route':r['id'],'before':before,'after':after,'distance_m':dist(before,after),'model':m}
   print('PASS representative',r['kind'],dist(before,after),m,flush=True)
  # Native villager offers, and actual restaurant/beach guest animation model switching.
  trade=dataof(merchant['uuid'],'Offers.Recipes');assert 'minecraft:emerald' in trade and ('minecraft:cookie' in trade or 'minecraft:cake' in trade)
  results['tests']['festival_merchant_offers']=trade
  cmd('scoreboard players set #gestures coast_meta 29');cmd('function coast:update')
  pose1=model(guest['uuid']);assert pose1.endswith('_1"'),pose1
  cmd('scoreboard players set #gestures coast_meta 39');cmd('function coast:update');pose0=model(guest['uuid']);assert pose0.endswith('_0"'),pose0
  results['tests']['guest_animation']={'pose0':pose0,'pose1':pose1}
  if plan.get('lights'):
   x,y,z=plan['lights'][0]
   cmd(f'forceload add {x} {z}');time.sleep(2);cmd('function coast:ensure_lights')
   cmd(f'execute if block {x} {y} {z} minecraft:light[level=14] run say COAST_LIGHT_CHECK_OK')
   wait('COAST_LIGHT_CHECK_OK',30);results['tests']['festival_real_light']=True
  # Normal game ticks must move a boat without manually calling its route function.
  boat=samples[0]['entities'][0]['uuid'];start=getpos(boat)
  cmd('function coast:resume');wait('Running function coast:resume',30);time.sleep(6)
  cmd('function coast:pause');wait('Running function coast:pause',30);end=getpos(boat)
  assert dist(start,end)>.4,(start,end);results['tests']['autonomous_boat']={'distance_m':dist(start,end)}
  time.sleep(1.0);stopped=getpos(boat);assert dist(end,stopped)==0;results['tests']['pause_stops_movement']=True
  # Ensure no parser failures in the new pack.
  bad=[l for l in lines if ('Failed to load function coast:' in l or 'Failed to parse' in l and 'coast:' in l)]
  assert not bad,bad
  results['success']=True
  (overlay/'coast_server_test_results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n');(work/'server_test_results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
  print('ALL COAST SERVER TESTS PASSED',flush=True)
 finally:
  try:cmd('stop');proc.wait(timeout=45)
  except Exception:proc.kill()
  log.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--jar',type=Path,required=True);a=p.parse_args();main(a.base,a.work,a.jar)
