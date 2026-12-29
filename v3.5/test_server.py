"""Private official 1.21.4 test on actual shipping landscape chunks, not a synthetic flat world."""
from planner import *
import os,zipfile,shutil,gzip,json,math,subprocess,re,threading,queue,time,hashlib
SERVER_SHA='4707d00eb834b446575d89a61a11b5d548d8c001'
def main(base,work,jar):
 assert os.getenv('ACCEPT_MOJANG_EULA')=='1'
 with open(jar,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==SERVER_SHA
 work=Path(work);overlay=work/'overlay';root=overlay/PREFIX;test=work/'server_fixture';dest=test/'world';dest.mkdir(parents=True,exist_ok=True)
 report=json.loads((work/'landscape_validation.json').read_text())
 samples=report['test_samples'];plants=report['plant_test_samples']
 locations=[r['pos'] for r in samples]+[[r['x'],r['y'],r['z']] for r in plants]
 n,d=Reader(gzip.decompress((root/'level.dat').read_bytes())).root();a=get(d,'Data');g=get(a,'GameRules');g['spawnChunkRadius']=T(8,'0');g['randomTickSpeed']=T(8,'0')
 for k,v in zip(('SpawnX','SpawnY','SpawnZ'),locations[0]):a[k]=T(3,math.floor(v))
 (dest/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 regions=set()
 for x,y,z in locations:
  for i in range(-2,3):
   for j in range(-2,3):regions.add(((math.floor(x/16)+i)//32,(math.floor(z/16)+j)//32))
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
 result={'minecraft_java':'1.21.4','server_jar_sha1':SERVER_SHA,'fixture':'actual copied landscape chunks, private loopback-only','tests':[]}
 try:
  print(wait(r'Done \(',240),flush=True)
  for namespace in ('coast','traffic','living'):
   cmd('function '+namespace+':pause');wait('Running function '+namespace+':pause',30)
  cmd('datapack list enabled');s=wait('enabled',30);assert 'aracaju_landscape' in s and 'aracaju_neighborhoods' in s and 'aracaju_streets' in s and 'aracaju_interiors' in s and 'aracaju_living' in s and 'architecture' in s,s
  result['enabled_datapacks']=s.strip()
  cmd('function natureza:tour');wait('Running function natureza:tour',30)
  for r in samples:
   x,y,z=r['pos'];X=math.floor(x);Z=math.floor(z)
   cmd(f'forceload add {X-16} {Z-16} {X+16} {Z+16}')
   time.sleep(3)
   uid=r['uuid'];m=dataof(uid,'item.components."minecraft:item_model"')
   expected='aracaju:landscape35_'+r['model']
   assert expected in m,(r,m)
   assert 'landscape35_object' in dataof(uid,'Tags')
   scales=[float(v) for v in re.findall(r'([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)f',dataof(uid,'transformation.scale'))]
   assert len(scales)==3 and all(abs(a-b)<max(.01,abs(b)*.0001) for a,b in zip(scales,r['scale'])),(scales,r['scale'])
   if r['support_cells']:
    a,b,c,block=min(r['support_cells'],key=lambda t:math.hypot(t[0]-x,t[2]-z))
    cmd(f'execute if block {a} {b} {c} minecraft:{block} run say LANDSCAPE_SUPPORT_OK');wait('LANDSCAPE_SUPPORT_OK',20)
   if r['air_cells']:
    a,b,c,block=min(r['air_cells'],key=lambda t:math.hypot(t[0]-x,t[2]-z))
    cmd(f'execute if block {a} {b} {c} minecraft:{block} run say LANDSCAPE_CLEAR_OK');wait('LANDSCAPE_CLEAR_OK',20)
   result['tests'].append({'uuid':uid,'kind':r['kind'],'model':m,'position':r['pos']})
   print('PASS',result['tests'][-1],flush=True)
   cmd(f'forceload remove {X-16} {Z-16} {X+16} {Z+16}')
  result['real_plant_tests']=[]
  for r in plants:
   x,y,z=r['x'],r['y'],r['z'];cmd(f'forceload add {x-16} {z-16} {x+16} {z+16}');time.sleep(3)
   cmd(f"execute if block {x} {y} {z} minecraft:{r['new']} run say REAL_PLANT_OK");wait('REAL_PLANT_OK',20)
   cmd(f"execute if block {x} {y-1} {z} minecraft:{r['support']} run say PLANT_SUPPORT_OK");wait('PLANT_SUPPORT_OK',20)
   result['real_plant_tests'].append({'plant':r['new'],'support':r['support'],'position':[x,y,z]});print('PASS REAL PLANT',result['real_plant_tests'][-1],flush=True)
   cmd(f'forceload remove {x-16} {z-16} {x+16} {z+16}')
  assert not [l for l in lines if ('Failed to load function natureza:' in l or 'Failed to parse' in l and 'natureza:' in l)]
  result['success']=True
  (work/'server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');(overlay/'landscape_server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
  print('ALL LANDSCAPE SERVER TESTS PASSED',flush=True)
 finally:
  try:cmd('stop');proc.wait(timeout=45)
  except Exception:proc.kill()
  log.close()
if __name__=='__main__':main(*sys.argv[1:])
