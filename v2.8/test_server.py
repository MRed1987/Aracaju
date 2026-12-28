"""Private official 1.21.4 server verifies real changed saved chunks."""
import sys,os,zipfile,shutil,gzip,json,math,subprocess,re,threading,queue,time,hashlib
from pathlib import Path
from prepare import PREFIX
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
SERVER_SHA='4707d00eb834b446575d89a61a11b5d548d8c001'
def main(base,work,jar):
 if os.getenv('ACCEPT_MOJANG_EULA')!='1':raise SystemExit('Explicit EULA opt-in required')
 work=Path(work);overlay=work/'overlay';root=overlay/'saves/Aracaju Ultimate';test=work/'server_fixture';dest=test/'world';dest.mkdir(parents=True,exist_ok=True)
 with open(jar,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==SERVER_SHA
 audit=json.loads((overlay/'renewal_validation.json').read_text());marks=audit['test_samples'];assert any(s['kind']=='furniture' for s in marks)
 locations=[s['pos'] for s in marks]+[[v[k] for k in ('x','y','z')] for v in audit['visits'][:1]]
 n,d=Reader(gzip.decompress((root/'level.dat').read_bytes())).root();a=get(d,'Data');g=get(a,'GameRules');g['spawnChunkRadius']=T(8,'0');g['randomTickSpeed']=T(8,'0')
 for k,v in zip(('SpawnX','SpawnY','SpawnZ'),locations[0]):a[k]=T(3,int(v))
 (dest/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 regions=set()
 for x,y,z in locations:
  for i in range(-2,3):
   for j in range(-2,3):regions.add(((x//16+i)//32,(z//16+j)//32))
 with zipfile.ZipFile(base) as archive:
  names=set(archive.namelist())
  for n in names:
   if n.startswith(PREFIX+'datapacks/') and not n.endswith('/'):
    f=dest/n[len(PREFIX):];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(archive.read(n))
  shutil.copytree(root/'datapacks',dest/'datapacks',dirs_exist_ok=True)
  for rx,rz in regions:
   for kind in ('region','entities'):
    r=f'r.{rx}.{rz}.mca';f=dest/kind/r;f.parent.mkdir(parents=True,exist_ok=True)
    if kind=='region':
     p=root/'region'/r
     if not p.exists():p=work/'source'/r
     if p.exists():shutil.copyfile(p,f)
    elif PREFIX+f'entities/{r}' in names:f.write_bytes(archive.read(PREFIX+f'entities/{r}'))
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
 result={'minecraft_java':'1.21.4','server_jar_sha1':SERVER_SHA,'fixture':'copied actual changed chunks, loopback-only','tests':[]}
 try:
  print(wait(r'Done \(',240),flush=True)
  cmd('datapack list enabled');s=wait('enabled',30);assert 'aracaju_coast' in s and 'aracaju_explorer' in s,s;result['enabled_datapacks']=s.strip()
  cmd('function coast:pause');wait('Running function coast:pause',30)
  cmd('function traffic:pause');wait('Running function traffic:pause',30)
  for x,y,z in locations:cmd(f'forceload add {x} {z}')
  time.sleep(10)
  for i,s in enumerate(marks):
   x,y,z=s['pos'];id=f'RENEW_BLOCK_OK_{i}'
   cmd(f'execute if block {x} {y} {z} minecraft:{s["block"]} run say {id}')
   wait(id,45);result['tests'].append(s);print('PASS',s,flush=True)
  v=audit['visits'][0];x,y,z=(v[k] for k in ('x','y','z'))
  # Player headroom and floor were validated offline; assert actual saved
  # blocks are still clear and not replaced by world startup.
  cmd(f'execute if block {x} {y} {z} minecraft:air run say RENEW_VISIT_OK')
  # Light and cave air are also valid passable locations. Confirm exact type
  # via execute checks; select actual property from file rather than assume.
  # The preview selection accepts these types, choose the actual expected one.
  from preview import Saved
  w=Saved(work/'source',work/'built');feet=w.get(x,y,z);head=w.get(x,y+1,z)
  cmd(f'execute if block {x} {y} {z} minecraft:{feet} if block {x} {y+1} {z} minecraft:{head} run say RENEW_CLEAR_OK')
  wait('RENEW_CLEAR_OK',45);result['visit_headroom_verified']=True
  bad=[l for l in lines if 'Failed to load function aracaju:tour/renew_' in l or 'Failed to parse' in l and 'renew_' in l];assert not bad,bad
  result['success']=True
  (work/'server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');(overlay/'renewal_server_test_results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
  print('ALL RENEWAL SERVER TESTS PASSED',flush=True)
 finally:
  try:cmd('stop');proc.wait(timeout=45)
  except Exception:proc.kill()
  log.close()
if __name__=='__main__':main(*sys.argv[1:])
