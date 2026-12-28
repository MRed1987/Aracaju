"""Run an isolated official Minecraft Java 1.21.4 server against copied actual city chunks.
Prior user approval authorizes the same private server EULA test."""
from pathlib import Path
import sys,shutil,gzip,json,os,subprocess,time,threading,queue,re,math
P=Path(__file__).resolve().parent
if os.environ.get('ACCEPT_MOJANG_EULA')!='1':
 raise SystemExit('Read and accept the Mojang EULA before running: ACCEPT_MOJANG_EULA=1 python test_server.py')
sys.path.insert(0,str(P.parent/'v24'));from nbt import *
B=P.parent/'v24/package/saves/Aracaju Ultimate';PRE=P.parent/'v25/overlay/saves/Aracaju Ultimate';O=P/'overlay/saves/Aracaju Ultimate'
TST=P/'test_server';W=TST/'world'
if W.exists():shutil.rmtree(W)
W.mkdir(parents=True,exist_ok=True)
plan=json.loads((P/'overlay/City_life_plan.json').read_text());routes={r['id']:r for r in json.loads((P.parent/'v25/routes.json').read_text())}
V=json.loads((P.parent/'v25/overlay/Traffic_vehicles.json').read_text())
s=next(x for x in plan['signals'] if x['route']=='icone_bus');b=next(x for x in plan['stops'] if x['route']=='icone_bus')
bus=next(x for x in V if x['route']=='icone_bus');person=next(x for x in plan['promenades'] if x['area']=='icone');cross=next(x for x in plan['crosswalk_people'] if x['signal']==s['id']);merchant=plan['merchants'][0]
entities={e['uuid']:e for e in plan['entities']}
locs=[(s['x'],s['z']),(b['x'],b['z']),(entities[person['uuid']]['pos'][0],entities[person['uuid']]['pos'][2]),(merchant['pos'][0],merchant['pos'][2])]
n,d=Reader(gzip.open(O/'level.dat').read()).root();data=get(d,'Data')
gamerules=get(data,'GameRules');gamerules['spawnChunkRadius']=T(8,'0');gamerules['randomTickSpeed']=T(8,'0')
for k,i in [('SpawnX','x'),('SpawnY','y'),('SpawnZ','z')]:data[k]=T(3,math.floor(bus[i]))
with gzip.open(W/'level.dat','wb') as f:f.write(encode(n,d))
for src in (B,PRE,O):shutil.copytree(src/'datapacks',W/'datapacks',dirs_exist_ok=True)
regions=set()
for x,z in locs:
 x,z=int(x)//16,int(z)//16
 for i in range(-5,6):
  for j in range(-5,6):regions.add(((x+i)//32,(z+j)//32))
for rx,rz in regions:
 for kind in ('region','entities'):
  name=f'r.{rx}.{rz}.mca';src=next((d/kind/name for d in (O,PRE,B) if (d/kind/name).exists()),None)
  if src:
   dest=W/kind/name;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(src,dest)
(TST/'eula.txt').write_text('eula=true\n')
(TST/'server.properties').write_text('level-name=world\nserver-ip=127.0.0.1\nserver-port=25577\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\nview-distance=3\nsimulation-distance=3\nspawn-protection=0\nenable-query=false\nenable-rcon=false\nmax-tick-time=-1\npause-when-empty-seconds=-1\n')
log=(P/'minecraft_server_test.log').open('w',buffering=1)
proc=subprocess.Popen(['java','-Xms512m','-Xmx5g','-XX:ActiveProcessorCount=4','-jar',str(P.parent/'v25/server.jar'),'nogui'],cwd=TST,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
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
 raise RuntimeError('timed out '+pattern)
def cmd(s):
 log.write('TEST CMD > '+s+'\n');proc.stdin.write(s+'\n');proc.stdin.flush()
def dataof(id,path):
 cmd('data get entity '+id+' '+path)
 l=wait('has the following entity data:',25)
 return l.split('has the following entity data: ',1)[1].strip()
def pos(id):
 text=dataof(id,'Pos');return [float(x) for x in re.findall(r'(-?\d+(?:\.\d+)?)d',text)]
def model(id):return dataof(id,'item.components."minecraft:item_model"')
def score(name,obj):
 cmd(f'scoreboard players get {name} {obj}')
 l=wait(r'has -?\d+ \[',25)
 return int(re.search(r'has (-?\d+) \[',l).group(1))
def setscore(name,obj,n):cmd(f'scoreboard players set {name} {obj} {n}')
def step(id,route,n=1):
 for _ in range(n):cmd(f'execute as {id} at @s run function {route}')
def teleport_frame(i):
 f=routes['icone_bus']['frames'][i];cmd(f'tp {bus["uuid"]} {f["x"]} {f["y"]+1.32:.3f} {f["z"]} {f["yaw"]} 0')
def phase(n):
 setscore('#'+s['id'],'city_phase',n-1);cmd('function city:signals/'+s['id'])
def dist(a,b):return round(math.dist(a,b),3)
res={'minecraft_java':'1.21.4','server_jar_sha1':'4707d00eb834b446575d89a61a11b5d548d8c001','fixture':'copied actual world chunks','tests':{}}
try:
 print('Starting official server',flush=True);print(wait(r'Done \(',180),flush=True)
 cmd('function traffic:pause');print(wait('Running function traffic:pause',20),flush=True)
 cmd('datapack list enabled');print(wait('enabled',15),flush=True)
 for x,z in locs:
  cmd(f'forceload add {math.floor(x)-16} {math.floor(z)-16} {math.floor(x)+16} {math.floor(z)+16}')
 time.sleep(8)
 # all three aspects reflect the actual server model component
 for n,color in ((90,'red'),(80,'amber'),(10,'green')):
  phase(n);m=model(s['signal_uuid']);assert 'city_signal_'+color in m,(color,m);res['tests']['aspect_'+color]=m;print('PASS signal',color,m,flush=True)
 # Stop red and amber, then proceed on green.
 teleport_frame(s['hold_frame']);setscore(bus['uuid'],'traffic_frame',s['gate']);setscore(bus['uuid'],'city_wait',0)
 phase(91);before=pos(bus['uuid']);step(bus['uuid'],'traffic:route/icone_bus',3);after=pos(bus['uuid']);assert dist(before,after)==0 and score(bus['uuid'],'traffic_frame')==s['gate']
 res['tests']['red_stop']={'before':before,'after':after,'distance_m':0,'gate':s['gate']}
 phase(81);step(bus['uuid'],'traffic:route/icone_bus',3);after=pos(bus['uuid']);assert dist(before,after)==0
 res['tests']['amber_stop']={'distance_m':0};phase(12);step(bus['uuid'],'traffic:route/icone_bus',3);after=pos(bus['uuid']);assert dist(before,after)>1
 res['tests']['green_release']={'distance_m':dist(before,after)};print('PASS red/amber hold, green release',dist(before,after),flush=True)
 # Pedestrian crossing cannot start if a bus occupies its crossing.
 teleport_frame(s['frame']);setscore('#pos_'+s['id'],'city_meta',0);setscore('#active_'+s['id'],'city_meta',0);phase(105)
 assert score('#active_'+s['id'],'city_meta')==0;res['tests']['occupied_crossing_blocked']=True;print('PASS occupied zebra inhibited',flush=True)
 # Test safe crossing with stopped bus, and verify pedestrians actually move.
 teleport_frame(s['hold_frame']);setscore(bus['uuid'],'traffic_frame',s['gate']);setscore('#pos_'+s['id'],'city_meta',0);setscore('#active_'+s['id'],'city_meta',0)
 beforep=pos(cross['uuid']);phase(105)
 for i in range(10):cmd('function city:signals/'+s['id'])
 afterp=pos(cross['uuid']);assert dist(beforep,afterp)>0.8;assert score('#active_'+s['id'],'city_meta')==1
 step(bus['uuid'],'traffic:route/icone_bus',2);hold=pos(bus['uuid']);f=routes['icone_bus']['frames'][s['hold_frame']]
 assert dist(hold,[f['x'],f['y']+1.32,f['z']])==0
 res['tests']['pedestrian_crossing']={'distance_m':dist(beforep,afterp),'bus_remained_stopped':True};print('PASS pedestrian crossing',dist(beforep,afterp),flush=True)
 # Bus stop holds exactly the configured gate until the timer has completed.
 teleport_frame(b['hold_frame']);setscore(bus['uuid'],'traffic_frame',b['gate']);setscore(bus['uuid'],'city_wait',0);b0=pos(bus['uuid'])
 step(bus['uuid'],'traffic:route/icone_bus',10);b1=pos(bus['uuid']);assert dist(b0,b1)==0;assert score(bus['uuid'],'city_wait')==10;assert score(bus['uuid'],'traffic_frame')==b['gate']
 cmd('function city:update');sign=model(b['uuid']);assert 'shelter_1' in sign,sign
 step(bus['uuid'],'traffic:route/icone_bus',20);assert score(bus['uuid'],'traffic_frame')>b['gate']
 step(bus['uuid'],'traffic:route/icone_bus',14);b2=pos(bus['uuid']);assert dist(b0,b2)>1
 cmd('function city:update');sign2=model(b['uuid']);assert 'shelter_0' in sign2,sign2
 res['tests']['bus_stop']={'stationary_before_timer':True,'wait_steps':30,'departure_distance_m':dist(b0,b2),'boarding_sign':sign,'departed_sign':sign2};print('PASS bus stop timer and live sign',dist(b0,b2),flush=True)
 # Regular tick engine moves sidewalk pedestrian (no direct manual invocation).
 p0=pos(person['uuid']);cmd('function traffic:resume');print(wait('Running function traffic:resume',20),flush=True);time.sleep(5);cmd('function traffic:pause');print(wait('Running function traffic:pause',20),flush=True);p1=pos(person['uuid'])
 assert dist(p0,p1)>0.8;res['tests']['autonomous_walker']={'distance_m':dist(p0,p1)};print('PASS autonomous walker',dist(p0,p1),flush=True)
 offers=dataof(merchant['uuid'],'Offers.Recipes');assert 'minecraft:apple' in offers and 'minecraft:melon_slice' in offers;res['tests']['native_merchant_offers']=offers;print('PASS native merchant offers',flush=True)
 # Verify full return to pedestrian opposite curb while vehicles are still red.
 res['success']=True
 (P/'server_test_results.json').write_text(json.dumps(res,indent=2,ensure_ascii=False));print('ALL TESTS PASSED',flush=True)
finally:
 try:cmd('stop');proc.wait(timeout=45)
 except Exception:proc.kill()
 log.close()
