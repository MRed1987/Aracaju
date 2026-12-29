"""Private official 1.21.4 test on actual shipping route chunks, not a synthetic flat world."""
from planner import *
import os,zipfile,shutil,gzip,json,math,subprocess,re,threading,queue,time,hashlib
SERVER_SHA='4707d00eb834b446575d89a61a11b5d548d8c001'
def main(base,work,jar):
 assert os.getenv('ACCEPT_MOJANG_EULA')=='1'
 with open(jar,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==SERVER_SHA
 work=Path(work);overlay=work/'overlay';root=overlay/PREFIX;test=work/'server_fixture';dest=test/'world';dest.mkdir(parents=True,exist_ok=True)
 plan=json.loads((overlay/'Living_city_plan.json').read_text())
 samples=[]
 for kind in ('car','bus','cart','walker'):
  r=next((r for r in plan['routes']+plan['walkers'] if r['kind']==kind),None)
  if r:samples.append(r)
 if len(samples)==1:samples+=plan['routes'][1:2]
 signs=[s for s in plan['stops'] if any(s['route']==r['id'] for r in samples)]
 locations=[e['pos'] for r in samples for e in r['entities']]+[s['entity']['pos'] for s in signs]
 n,d=Reader(gzip.decompress((root/'level.dat').read_bytes())).root();a=get(d,'Data');g=get(a,'GameRules');g['spawnChunkRadius']=T(8,'0');g['randomTickSpeed']=T(8,'0')
 for k,v in zip(('SpawnX','SpawnY','SpawnZ'),locations[0]):a[k]=T(3,math.floor(v))
 (dest/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 regions=set()
 for x,y,z in locations:
  for i in range(-4,5):
   for j in range(-4,5):regions.add(((math.floor(x/16)+i)//32,(math.floor(z/16)+j)//32))
 with zipfile.ZipFile(base) as archive:
  names=set(archive.namelist())
  for n in names:
   if n.startswith(PREFIX+'datapacks/') and not n.endswith('/'):
    f=dest/n[len(PREFIX):];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(archive.read(n))
  shutil.copytree(root/'datapacks',dest/'datapacks',dirs_exist_ok=True)
  for rx,rz in regions:
   for kind in ('region','entities'):
    r=f'{kind}/r.{rx}.{rz}.mca';f=dest/r;f.parent.mkdir(parents=True,exist_ok=True)
    if (root/r).exists():shutil.copyfile(root/r,f)
    elif PREFIX+r in names:f.write_bytes(archive.read(PREFIX+r))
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
  raise RuntimeError('timed out '+pattern+'\n'+''.join(lines[-30:]))
 def cmd(s):log.write('TEST CMD > '+s+'\n');proc.stdin.write(s+'\n');proc.stdin.flush()
 def dataof(uid,key):
  cmd('data get entity '+uid+' '+key)
  return wait('has the following entity data:',45).split('has the following entity data: ',1)[1].strip()
 def getpos(uid):
  nums=re.findall(r'([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)d',dataof(uid,'Pos'));assert len(nums)==3,nums;return list(map(float,nums))
 def model(uid):return dataof(uid,'item.components."minecraft:item_model"')
 result={'minecraft_java':'1.21.4','server_jar_sha1':SERVER_SHA,'fixture':'actual copied route chunks, private loopback-only','tests':[]}
 try:
  print(wait(r'Done \(',240),flush=True)
  cmd('function coast:pause');wait('Running function coast:pause',30)
  cmd('function traffic:pause');wait('Running function traffic:pause',30)
  cmd('function living:pause');wait('Running function living:pause',30)
  cmd('datapack list enabled');s=wait('enabled',30);assert 'aracaju_living' in s and 'architecture' in s and 'aracaju_coast' in s,s
  result['enabled_datapacks']=s.strip()
  for x,y,z in locations:
   X=math.floor(x);Z=math.floor(z);cmd(f'forceload add {X-32} {Z-32} {X+32} {Z+32}')
  time.sleep(10)
  for r in samples:
   e=r['entities'][0];uid=e['uuid'];kind=r['kind'];path=r['id'];start=getpos(uid)
   if kind=='bus':
    # Reset exactly to original bus-stop frame then exercise repeated dwell frames.
    p=e['pos'];cmd(f'tp {uid} {p[0]} {p[1]} {p[2]} {e["yaw"]} 0');cmd(f'scoreboard players set {uid} live_frame 0')
    before=getpos(uid)
    for _ in range(8):cmd(f'execute as {uid} at @s run function living:route/{path}')
    after=getpos(uid);assert math.dist(before,after)<.01,(before,after)
    assert 'live_waiting' in dataof(uid,'Tags')
    result['bus_dwell_distance_m']=round(math.dist(before,after),3)
    for ss in signs:
     if ss['route']==path:
      cmd('function living:update');m=model(ss['entity']['uuid']);assert 'city_pole_1' in m,m;result['bus_stop_boarding_indicator']=m
    cmd(f'scoreboard players set {uid} live_frame {r["dwell_frames"]}')
   elif kind=='walker':cmd(f'scoreboard players set {uid} live_frame 11')
   before=getpos(uid)
   for _ in range(12):cmd(f'execute as {uid} at @s run function living:route/{path}')
   end=getpos(uid);m=model(uid);dist=math.dist(before,end)
   assert dist>.45,(path,kind,before,end,m)
   assert 'aracaju:' in m
   result['tests'].append({'route':path,'kind':kind,'before':before,'after':end,'distance_m':round(dist,3),'model':m})
   print('PASS',result['tests'][-1],flush=True)
  r=next((r for r in samples if r['kind']=='car'),samples[0]);uid=r['entities'][0]['uuid'];before=getpos(uid)
  cmd('function living:resume');wait('Running function living:resume',30);time.sleep(5)
  cmd('function living:pause');wait('Running function living:pause',30);after=getpos(uid)
  assert math.dist(before,after)>.35,(before,after)
  time.sleep(1.2);stopped=getpos(uid);assert math.dist(after,stopped)<.001
  result['autonomous_movement_m']=round(math.dist(before,after),3);result['pause_stops_movement']=True
  assert not [l for l in lines if ('Failed to load function living:' in l or 'Failed to parse' in l and 'living:' in l)]
  result['success']=True
  (work/'server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');(overlay/'living_server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
  print('ALL LIVING CITY SERVER TESTS PASSED',flush=True)
 finally:
  try:cmd('stop');proc.wait(timeout=45)
  except Exception:proc.kill()
  log.close()
if __name__=='__main__':main(*sys.argv[1:])
