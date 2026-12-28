"""Private temporary Minecraft 1.21.4 server test; never modifies the shipping world."""
from pathlib import Path
import sys,shutil,gzip,json,os,subprocess,time,threading,queue,re,math
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v24'));from nbt import *
B=P.parent/'v24/package/saves/Aracaju Ultimate';O=P/'overlay/saves/Aracaju Ultimate'
TST=P/'test_server';W=TST/'world';W.mkdir(parents=True,exist_ok=True)
V=json.loads((P/'overlay/Traffic_vehicles.json').read_text())
selected=[next(v for v in V if v['route']==rid) for rid in ('icone_bus','aruana_car','mercado_cart','ilha_boat')]
# independent temporary fixture with actual city chunks, not a synthetic flat world
n,d=Reader(gzip.open(O/'level.dat').read()).root();data=get(d,'Data')
gamerules=get(data,'GameRules');gamerules['spawnChunkRadius']=T(8,'0');gamerules['randomTickSpeed']=T(8,'0')
for k,i in [('SpawnX','x'),('SpawnY','y'),('SpawnZ','z')]:data[k]=T(3,math.floor(selected[0][i]))
with gzip.open(W/'level.dat','wb') as f:f.write(encode(n,d))
shutil.copytree(B/'datapacks',W/'datapacks',dirs_exist_ok=True);shutil.copytree(O/'datapacks',W/'datapacks',dirs_exist_ok=True)
regions=set()
for v in selected:
 x,z=int(v['x'])//16,int(v['z'])//16
 for i in range(-5,6):
  for j in range(-5,6):regions.add(((x+i)//32,(z+j)//32))
for rx,rz in regions:
 for kind in ('region','entities'):
  name=f'r.{rx}.{rz}.mca';src=O/kind/name if (O/kind/name).exists() else B/kind/name
  if src.exists():
   dest=W/kind/name;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(src,dest)
(TST/'eula.txt').write_text('eula=true\n') # user explicitly approved local test
(TST/'server.properties').write_text('level-name=world\nserver-ip=127.0.0.1\nserver-port=25577\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\nview-distance=3\nsimulation-distance=3\nspawn-protection=0\nenable-query=false\nenable-rcon=false\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
log=(P/'minecraft_server_test.log').open('w',buffering=1)
proc=subprocess.Popen(['java','-Xms512m','-Xmx5g','-XX:ActiveProcessorCount=4','-jar',str(P/'server.jar'),'nogui'],cwd=TST,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
q=queue.Queue();lines=[]
def reader():
 for line in proc.stdout:
  log.write(line);lines.append(line);q.put(line)
threading.Thread(target=reader,daemon=True).start()
def wait(pattern,timeout=60):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  if proc.poll() is not None:raise RuntimeError('server exited '+str(proc.returncode))
  try:line=q.get(timeout=.5)
  except queue.Empty:continue
  if re.search(pattern,line):return line
 raise RuntimeError('timed out '+pattern)
def cmd(s):
 log.write('TEST CMD > '+s+'\n');proc.stdin.write(s+'\n');proc.stdin.flush()
def getpos(v):
 cmd('data get entity '+v['uuid']+' Pos')
 l=wait('has the following entity data: \\[',45)
 return l.split('has the following entity data: ',1)[1].strip()
try:
 print('Starting original Mojang server...',flush=True)
 print(wait(r'Done \(',180),flush=True)
 cmd('function traffic:pause');print(wait('Running function traffic:pause',20),flush=True)
 cmd('datapack list enabled');print(wait('enabled',15),flush=True)
 for r in selected:
  x,z=int(r['x']),int(r['z'])
  cmd(f'forceload add {x-16} {z-16} {x+16} {z+16}')
 time.sleep(8)
 before={}
 for v in selected:
  before[v['uuid']]=getpos(v);print(v['route'],'BEFORE',before[v['uuid']],flush=True)
 cmd('function traffic:resume');print(wait('Running function traffic:resume',20),flush=True)
 time.sleep(9)
 cmd('function traffic:pause');print(wait('Running function traffic:pause',20),flush=True)
 after={}
 for v in selected:
  after[v['uuid']]=getpos(v);print(v['route'],'AFTER',after[v['uuid']],flush=True)
 cmd('data get storage traffic:routes icone_bus[0]');print(wait('has the following contents',15),flush=True)
 result={'server_version':'1.21.4','server_jar_sha1':'4707d00eb834b446575d89a61a11b5d548d8c001','actual_game_motor':True,'routes':[]}
 for v in selected:
  key=v['uuid'];assert before[key]!=after[key],v['route']+' failed to move'
  result['routes'].append({'route':v['route'],'uuid':key,'before':before[key],'after':after[key],'moved':True})
 (P/'server_test_results.json').write_text(json.dumps(result,indent=2))
 print('PASS: all four vehicle categories changed position in Minecraft 1.21.4.',flush=True)
finally:
 try:cmd('stop');proc.wait(timeout=45)
 except Exception:proc.kill()
 log.close()
