"""Verify one actual newly placed compact inventory block display in official game engine."""
import os,sys,zipfile,shutil,gzip,json,subprocess,re,threading,queue,time,hashlib
from pathlib import Path
from build import *
SERVER_SHA='4707d00eb834b446575d89a61a11b5d548d8c001'
def main(base,work,jar):
 assert os.getenv('ACCEPT_MOJANG_EULA')=='1'
 base=Path(base);work=Path(work);overlay=work/'overlay';root=overlay/PREFIX;test=work/'server_fixture';dest=test/'world';dest.mkdir(parents=True,exist_ok=True)
 with open(jar,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==SERVER_SHA
 audit=json.loads((work/'compact_inventory_validation.json').read_text());s=audit['sample'];x,y,z=s['pos']
 n,d=Reader(gzip.decompress((root/'level.dat').read_bytes())).root();a=get(d,'Data');g=get(a,'GameRules');g['spawnChunkRadius']=T(8,'0');g['randomTickSpeed']=T(8,'0')
 for k,v in zip(('SpawnX','SpawnY','SpawnZ'),(x,y,z)):a[k]=T(3,v)
 (dest/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 regions={((x//16+i)//32,(z//16+j)//32) for i in range(-2,3) for j in range(-2,3)}
 with zipfile.ZipFile(base) as archive:
  names=set(archive.namelist())
  for n in names:
   if n.startswith(PREFIX+'datapacks/') and not n.endswith('/'):
    f=dest/n[len(PREFIX):];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(archive.read(n))
  for rx,rz in regions:
   for kind in ('region','entities'):
    r=f'r.{rx}.{rz}.mca';f=dest/kind/r;f.parent.mkdir(parents=True,exist_ok=True)
    p=root/kind/r
    if p.exists():shutil.copyfile(p,f)
    elif PREFIX+f'{kind}/{r}' in names:f.write_bytes(archive.read(PREFIX+f'{kind}/{r}'))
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
   if proc.poll() is not None:raise RuntimeError('server exited')
   try:line=q.get(timeout=.5)
   except queue.Empty:continue
   if re.search(pattern,line):return line
  raise RuntimeError('timed out '+pattern+'\n'+''.join(lines[-30:]))
 def cmd(s):log.write('TEST CMD > '+s+'\n');proc.stdin.write(s+'\n');proc.stdin.flush()
 try:
  print(wait(r'Done \(',240),flush=True);cmd('function coast:pause');wait('Running function coast:pause',30);cmd('function traffic:pause');wait('Running function traffic:pause',30)
  cmd(f'forceload add {x} {z}');time.sleep(8)
  cmd(f'data get entity {s["uuid"]} block_state.Name');res=wait('has the following entity data:',45);assert 'minecraft:'+s['block'] in res,res
  cmd(f'data get entity {s["uuid"]} transformation.scale');scale=wait('has the following entity data:',45)
  cmd(f'data get entity {s["uuid"]} Tags');tags=wait('has the following entity data:',45);assert 'renewal_compact_inventory' in tags,tags
  w=Saved(work/'source');feet=w.get(x,y,z);head=w.get(x,y+1,z)
  cmd(f'execute if block {x} {y} {z} minecraft:{feet} if block {x} {y+1} {z} minecraft:{head} run say COMPACT_CLEAR_OK');wait('COMPACT_CLEAR_OK',45)
  r={'success':True,'minecraft_java':'1.21.4','server_jar_sha1':SERVER_SHA,'sample':s,'block_state':res.strip(),'scale':scale.strip(),'tags':tags.strip(),'headroom_verified':True}
  write(work/'server_test_results.json',r);write(overlay/'compact_inventory_server_test_results.json',r);print('PASS compact actual display and headroom',flush=True)
 finally:
  try:cmd('stop');proc.wait(timeout=45)
  except Exception:proc.kill()
  log.close()
if __name__=='__main__':main(*sys.argv[1:])
