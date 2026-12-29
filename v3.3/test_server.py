"""Private official 1.21.4 test on actual shipping street chunks, not a synthetic flat world."""
from planner import *
import os,zipfile,shutil,gzip,json,math,subprocess,re,threading,queue,time,hashlib
SERVER_SHA='4707d00eb834b446575d89a61a11b5d548d8c001'
def main(base,work,jar):
 assert os.getenv('ACCEPT_MOJANG_EULA')=='1'
 with open(jar,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==SERVER_SHA
 work=Path(work);overlay=work/'overlay';root=overlay/PREFIX;test=work/'server_fixture';dest=test/'world';dest.mkdir(parents=True,exist_ok=True)
 report=json.loads((work/'streetscape_validation.json').read_text())
 samples=report['test_samples']
 locations=[r['pos'] for r in samples]+[[a,b,c] for r in samples if r['kind']=='utility_wire' for a,b,c,_ in r['support_cells']]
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
 result={'minecraft_java':'1.21.4','server_jar_sha1':SERVER_SHA,'fixture':'actual copied streetscape chunks, private loopback-only','tests':[]}
 try:
  print(wait(r'Done \(',240),flush=True)
  for namespace in ('coast','traffic','living'):
   cmd('function '+namespace+':pause');wait('Running function '+namespace+':pause',30)
  cmd('datapack list enabled');s=wait('enabled',30);assert 'aracaju_streets' in s and 'aracaju_interiors' in s and 'aracaju_living' in s and 'architecture' in s,s
  result['enabled_datapacks']=s.strip()
  cmd('function ruas:tour');wait('Running function ruas:tour',30)
  for r in samples:
   x,y,z=r['pos'];X=math.floor(x);Z=math.floor(z)
   cmd(f'forceload add {X-16} {Z-16} {X+16} {Z+16}')
   time.sleep(3)
   uid=r['uuid'];m=dataof(uid,'item.components."minecraft:item_model"')
   expected='aracaju:street33_'+r['model']
   assert (expected in m if r['kind']!='traffic_signal' else 'aracaju:street33_signal_' in m),(r,m)
   assert 'street33_object' in dataof(uid,'Tags')
   scales=[float(v) for v in re.findall(r'([-+]?\d+(?:\.\d+)?(?:[Ee][-+]?\d+)?)f',dataof(uid,'transformation.scale'))]
   assert len(scales)==3 and all(abs(a-b)<max(.01,abs(b)*.0001) for a,b in zip(scales,r['scale'])),(scales,r['scale'])
   if r['support_cells']:
    a,b,c,block=r['support_cells'][0]
    if r['kind']=='utility_wire':cmd(f'forceload add {a} {c}');time.sleep(2)
    cmd(f'execute if block {a} {b} {c} minecraft:{block} run say STREET_SUPPORT_OK');wait('STREET_SUPPORT_OK',20)
   if r['kind'] in ('mapped_lamp','inferred_lamp'):
    cmd('function ruas:lighting');wait('Running function ruas:lighting',20)
    a,b,c=math.floor(x),math.floor(y)+4,math.floor(z)
    cmd(f'execute if block {a} {b} {c} minecraft:light[level=15] run say REAL_LIGHT_OK');wait('REAL_LIGHT_OK',20);result['verified_real_light']=True
   if r['kind']=='traffic_signal':
    cmd('scoreboard players set #phase street33_meta 15');cmd('function ruas:signals');wait('Running function ruas:signals',20)
    assert 'street33_signal_green' in dataof(uid,'item.components."minecraft:item_model"')
    cmd('scoreboard players set #phase street33_meta 29');cmd('function ruas:signals');wait('Running function ruas:signals',20)
    assert 'street33_signal_amber' in dataof(uid,'item.components."minecraft:item_model"')
    result['verified_signal_model_changes']=True
   result['tests'].append({'uuid':uid,'kind':r['kind'],'model':m,'position':r['pos']})
   print('PASS',result['tests'][-1],flush=True)
   cmd(f'forceload remove {X-16} {Z-16} {X+16} {Z+16}')
  assert not [l for l in lines if ('Failed to load function ruas:' in l or 'Failed to parse' in l and 'ruas:' in l)]
  result['success']=True
  (work/'server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');(overlay/'streetscape_server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
  print('ALL STREETSCAPE SERVER TESTS PASSED',flush=True)
 finally:
  try:cmd('stop');proc.wait(timeout=45)
  except Exception:proc.kill()
  log.close()
if __name__=='__main__':main(*sys.argv[1:])
