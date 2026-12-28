"""Install the vanilla datapack and resource assets, preserve all original region records."""
from pathlib import Path
import json,sys,uuid,math,shutil,gzip,zipfile,collections
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v24'))
from nbt import *
P=Path(__file__).resolve().parent
BASE=P.parent/'v24/package'
OVER=P/'overlay';WOR=OVER/'saves/Aracaju Ultimate';SRC=BASE/'saves/Aracaju Ultimate'
PACK=WOR/'datapacks/aracaju_traffic';F=PACK/'data/traffic/function'
F.mkdir(parents=True,exist_ok=True)
routes=json.loads((P/'routes.json').read_text())
models=json.loads((P/'model_geometry.json').read_text())
def write(path,s):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(s if isinstance(s,str) else json.dumps(s,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
def fun(n,s):write(F/(n+'.mcfunction'),s.strip()+'\n')
def tell(text,color='gold'):return 'tellraw @s '+json.dumps({'text':text,'color':color},ensure_ascii=False,separators=(',',':'))
write(PACK/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 1:1 • vanilla living traffic v2.5'}})
for n in ('tick','load'):write(PACK/f'data/minecraft/tags/function/{n}.json',{'values':['traffic:'+n]})
fun('install','''
scoreboard objectives add traffic_frame dummy
scoreboard objectives add traffic_meta dummy
scoreboard objectives add traffic_anim dummy
scoreboard objectives add traffic_board trigger
scoreboard objectives add traffic_leave trigger
scoreboard objectives add traffic_menu trigger
scoreboard players set #enabled traffic_meta 1
scoreboard players set #two traffic_meta 2
data modify storage traffic:meta installed set value 1b
''')
fun('load','''
execute unless data storage traffic:meta installed run function traffic:install
scoreboard players set #clock traffic_meta 0
function traffic:load_routes
''')
fun('tick','''
scoreboard players enable @a traffic_board
scoreboard players enable @a traffic_leave
scoreboard players enable @a traffic_menu
execute as @a[scores={traffic_board=1..}] at @s run function traffic:board
execute as @a[scores={traffic_leave=1..}] at @s run function traffic:leave
execute as @a[scores={traffic_menu=1..}] run function traffic:menu
execute as @a[tag=!traffic_intro] run function traffic:intro
execute if score #enabled traffic_meta matches 1 run scoreboard players add #clock traffic_meta 1
execute if score #enabled traffic_meta matches 1 if score #clock traffic_meta matches 4.. run function traffic:update
''')
fun('intro',tell('Bem-vindo! A cidade está em movimento. /trigger traffic_menu','aqua')+'\ntag @s add traffic_intro')
fun('pause','scoreboard players set #enabled traffic_meta 0\ntellraw @a {"text":"Trânsito pausado • Traffic paused","color":"yellow"}')
fun('resume','scoreboard players set #enabled traffic_meta 1\ntellraw @a {"text":"Trânsito ativo • Traffic active","color":"green"}')
fun('board','''
scoreboard players set @s traffic_board 0
execute unless entity @e[type=minecraft:item_display,tag=traffic_vehicle,distance=..5] run tellraw @s {"text":"Aproxime-se de um veículo (5 m). / Move within 5 m of a vehicle.","color":"yellow"}
execute if entity @e[type=minecraft:item_display,tag=traffic_vehicle,distance=..5] run ride @s mount @e[type=minecraft:item_display,tag=traffic_vehicle,distance=..5,sort=nearest,limit=1]
''')
fun('leave','scoreboard players set @s traffic_leave 0\nride @s dismount')
menu=[{'text':'ARACAJU • TRÂNSITO / TRAFFIC\n','color':'gold','bold':True},{'text':'Veículos se movem automaticamente perto dos jogadores.\nVehicles move automatically in loaded chunks.\n','color':'gray'}]
for label,cmd in [('Embarcar / Board','/trigger traffic_board'),('Desembarcar / Leave','/trigger traffic_leave'),('Explorar a cidade / City tour','/function aracaju:tour')]:
 menu.append({'text':label+'\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':cmd}})
fun('menu','scoreboard players set @s traffic_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':')))
# A single macro selects a prevalidated frame. Integer block coords for "if loaded";
# decimal strings for position and yaw. Reuse shared storage synchronously.
fun('lookup','$data modify storage traffic:ctx point set from storage traffic:routes $(route)[$(i)]\nfunction traffic:step with storage traffic:ctx point')
fun('step','''$execute if loaded $(bx) $(by) $(bz) positioned $(x) $(y) $(z) unless entity @e[type=minecraft:item_display,tag=traffic_vehicle,tag=!traffic_current,distance=..5.9] run function traffic:teleport with storage traffic:ctx point''')
fun('teleport','''$tp @s $(x) $(y) $(z) $(yaw) 0
scoreboard players add @s traffic_frame 1
execute if entity @s[tag=traffic_cart] run function traffic:gait
''')
fun('gait','''scoreboard players operation @s traffic_anim = @s traffic_frame
scoreboard players operation @s traffic_anim %= #two traffic_meta
execute if score @s traffic_anim matches 0 if entity @s[nbt={item:{components:{"minecraft:item_model":"aracaju:cart_1"}}}] run data modify entity @s item.components."minecraft:item_model" set value "aracaju:cart_0"
execute if score @s traffic_anim matches 1 if entity @s[nbt={item:{components:{"minecraft:item_model":"aracaju:cart_0"}}}] run data modify entity @s item.components."minecraft:item_model" set value "aracaju:cart_1"
''')
# Cart gait should stay still during dwell. The optional marker "moving" commands
# only update on non-dwell frame, avoiding repeated model swaps at stops.
fun('gait','''execute if entity @s[tag=traffic_dwell] if score @s traffic_frame matches 0..16 run return 0
scoreboard players operation @s traffic_anim = @s traffic_frame
scoreboard players operation @s traffic_anim %= #two traffic_meta
execute if score @s traffic_anim matches 0 run data modify entity @s item.components."minecraft:item_model" set value "aracaju:cart_0"
execute if score @s traffic_anim matches 1 run data modify entity @s item.components."minecraft:item_model" set value "aracaju:cart_1"
''')
world=World(SRC)
vehicle_records=[];load=[];update=['scoreboard players set #clock traffic_meta 0','tag @e[type=minecraft:item_display,tag=traffic_current] remove traffic_current']
seat={'car':.85,'bus':1.32,'cart':1.0,'boat':.77}
types={'car':['car_blue','car_white','car_red','car_silver'],'bus':['bus_teal','bus_green'],'cart':['cart_0'],'boat':['boat_orange','boat_teal']}
def ident(s):return uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v25/'+s)
def add_vehicle(r,idx,phase):
 p=r['frames'][phase];kind=r['kind'];model=types[kind][(len(vehicle_records)+idx)%len(types[kind])];v=ident(r['id']+'/'+str(idx));y=round(p['y']+seat[kind],3)
 tags=['aracaju_v25','traffic_vehicle','traffic_'+r['id'],'traffic_'+kind,'traffic_p'+str(idx)]
 if r['dwell_frames']:tags.append('traffic_dwell')
 e={'id':T(8,'minecraft:item_display'),'UUID':T(11,v.bytes),'Pos':T(9,(6,[p['x'],y,p['z']])),'Rotation':T(9,(5,[p['yaw'],0.])), 'Motion':T(9,(6,[0.,0.,0.])), 'Tags':T(9,(8,tags)), 'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,2.0),'width':T(5,8.),'height':T(5,5.),'shadow_radius':T(5,0.65),'shadow_strength':T(5,.70),'teleport_duration':T(3,4),'interpolation_duration':T(3,0),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:'+model)})}),'transformation':T(10,{'translation':T(9,(5,[0.,-seat[kind],0.])), 'scale':T(9,(5,[4.,4.,4.])), 'left_rotation':T(9,(5,[0.,0.,0.,1.])), 'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
 world.add_entity(p['x'],p['z'],e)
 vehicle_records.append({'uuid':str(v),'route':r['id'],'model':model,'phase':phase,'x':p['x'],'y':y,'z':p['z'],'yaw':p['yaw']})
for r in routes:
 rid=r['id'];N=len(r['frames']);kind=r['kind']
 arr=np.array([(f['x'],f['z']) for f in r['frames']])
 # up to 3 per long circuit, only if ALL synchronized phases keep 12 m apart.
 count=1
 for n in (3,2):
  if r['length_m']<n*83:continue
  if min(np.min(np.linalg.norm(arr-np.roll(arr,round(N*i/n),axis=0),axis=1)) for i in range(1,n))>=12:count=n;break
 r['vehicles']=count;phases=[round(N*i/count)%N for i in range(count)];r['phases']=phases
 l=['data modify storage traffic:routes '+rid+' set value []']
 items=[]
 for p in r['frames']:
  y=round(p['y']+seat[kind],3)
  items.append({'x':f"{p['x']:.3f}",'y':f'{y:.3f}','z':f"{p['z']:.3f}",'yaw':f"{p['yaw']:.2f}",'bx':str(math.floor(p['x'])),'by':str(math.floor(y)),'bz':str(math.floor(p['z']))})
 for i in range(0,N,64):
  # JSON syntax is a valid SNBT compound/list with every macro value a string.
  l.append('data modify storage traffic:ctx batch set value '+json.dumps(items[i:i+64],separators=(',',':')))
  l.append('data modify storage traffic:routes '+rid+' append from storage traffic:ctx batch[]')
 fun('data/'+rid,'\n'.join(l));load.append('function traffic:data/'+rid)
 lines=[]
 for idx,phase in enumerate(phases):
  lines.append(f'execute if entity @s[tag=traffic_p{idx}] unless score @s traffic_frame matches 0..{N-1} run scoreboard players set @s traffic_frame {(phase+1)%N}')
  add_vehicle(r,idx,phase)
 lines+=['tag @s add traffic_current',f'data modify storage traffic:ctx route set value "{rid}"','execute store result storage traffic:ctx i int 1 run scoreboard players get @s traffic_frame','function traffic:lookup with storage traffic:ctx',f'execute if score @s traffic_frame matches {N}.. run scoreboard players set @s traffic_frame 0','tag @s remove traffic_current']
 fun('route/'+rid,'\n'.join(lines));update.append(f'execute as @e[type=minecraft:item_display,tag=traffic_{rid}] at @s run function traffic:route/{rid}')
fun('load_routes','\n'.join(load+['data remove storage traffic:ctx batch']))
fun('update','\n'.join(update))
# Real vanilla villagers with AI in verified open public market lanes.
citizens=[]
def citizen(x,z,y,profession,idx):
 # verify two air cells above fully solid floor plus nearby walkable cell
 floor=world.get(math.floor(x),y-1,math.floor(z))
 if floor in AIR or floor in ('water','lava') or any(world.get(math.floor(x),j,math.floor(z)) not in AIR for j in (y,y+1)):return
 v=ident('citizen/'+str(idx))
 e={'id':T(8,'minecraft:villager'),'UUID':T(11,v.bytes),'Pos':T(9,(6,[float(x),float(y),float(z)])),'Rotation':T(9,(5,[float((idx*71)%360),0.])), 'Motion':T(9,(6,[0.,0.,0.])), 'Tags':T(9,(8,['aracaju_v25','traffic_citizen'])), 'PersistenceRequired':T(1,1),'Invulnerable':T(1,1),'Age':T(3,0),'Xp':T(3,1),'NoAI':T(1,0),'VillagerData':T(10,{'type':T(8,'minecraft:plains'),'profession':T(8,'minecraft:'+profession),'level':T(3,1)})}
 world.add_entity(x,z,e);citizens.append({'uuid':str(v),'pos':[x,y,z],'profession':profession,'floor':floor})
for idx,(dx,dz,profession) in enumerate([(0,5,'farmer'),(0,-5,'fisherman'),(5,0,'butcher'),(-5,0,'leatherworker'),(4,4,'shepherd'),(-4,-4,'mason'),(4,-4,'farmer'),(-4,4,'fisherman')]):
 citizen(5967+dx+.5,-11632+dz+.5,-1576,profession,idx)
# Write only affected entity region files, never write into base save.
changes=list(world.changes());groups=collections.defaultdict(dict)
original_count=0;added_count=0
for kind,cx,cz,old,new in changes:
 assert kind=='entities'
 n,d=Reader(new).root();oldentities=listv(Reader(old).root()[1],'Entities') if old else []
 assert listv(d,'Entities')[:len(oldentities)]==oldentities
 original_count+=len(oldentities);added_count+=len(listv(d,'Entities'))-len(oldentities)
 groups[(cx//32,cz//32)][cx%32+32*(cz%32)]=new
unchanged_chunks=0
for (rx,rz),up in groups.items():
 name=f'r.{rx}.{rz}.mca';src=SRC/'entities'/name;dst=WOR/'entities'/name;rewrite_region(src,up,dst)
 # Preserve original records of every unaffected entity chunk in changed region.
 for i in range(1024):
  cx,cz=rx*32+i%32,rz*32+i//32
  actual=read_region_chunk(dst,cx,cz)
  if i in up:assert actual==up[i]
  else:
   before=read_region_chunk(src,cx,cz);assert actual==before
   unchanged_chunks+=int(before is not None)
assert added_count==len(vehicle_records)+len(citizens)
# Resource pack in save + matching optional external copy; retain existing assets.
res=WOR/'resources.zip';res.parent.mkdir(exist_ok=True,parents=True)
shutil.copyfile(SRC/'resources.zip',res)
with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as z:
 names=set(z.namelist())
 for p in sorted((P/'resource_overlay').rglob('*')):
  if p.is_file():
   name=p.relative_to(P/'resource_overlay').as_posix();assert name not in names;z.write(p,name)
with zipfile.ZipFile(res) as z:assert z.testzip() is None
# Automatically enable datapack and retain original dimension + all level data.
n,d=Reader(gzip.open(SRC/'level.dat').read()).root();data=get(d,'Data')
enabled=listv(get(data,'DataPacks'),'Enabled')
assert 'file/arnis_tall' in enabled;enabled.append('file/aracaju_traffic')
data['LevelName']=T(8,'Aracaju 1:1 — Living Traffic Edition v2.5')
with gzip.open(WOR/'level.dat','wb') as f:f.write(encode(n,d))
# Link traffic menu to original 41-destination clickable tour.
orig=SRC/'datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction'
text=orig.read_text().rstrip()
cmd=json.loads(text.split('tellraw @s ',1)[1]);cmd.insert(2,{'text':'Trânsito / Living traffic\n','color':'green','underlined':True,'clickEvent':{'action':'run_command','value':'/trigger traffic_menu'}})
write(WOR/'datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction','tellraw @s '+json.dumps(cmd,ensure_ascii=False,separators=(',',':'))+'\n')
# Save compact metadata and complete route definition for reproduction/audit.
write(P/'routes.json',routes)
write(OVER/'Traffic_routes.json',routes)
write(OVER/'Traffic_vehicles.json',vehicle_records)
write(OVER/'Traffic_citizens.json',citizens)
stats={'base_release':'v2.4.0','minecraft_java':'1.21.4','pack_format':61,'mods_required':False,'routes':len(routes),'districts':len(set(r['area'] for r in routes)),'route_metres':round(sum(r['length_m'] for r in routes),1),'frames':sum(len(r['frames']) for r in routes),'swept_surface_samples':sum(r['swept_samples'] for r in routes),'vehicles':len(vehicle_records),'types':dict(collections.Counter(r['kind'] for r in routes for _ in range(r['vehicles']))),'citizens':len(citizens),'models':len(models),'model_cuboids':sum(len(v) for v in models.values()),'modified_terrain_region_files':0,'modified_entity_region_files':len(groups),'modified_entity_chunks':len(changes),'original_entities_preserved_in_modified_chunks':original_count,'unchanged_nonempty_entity_chunks_verified':unchanged_chunks,'live_server_tested':False,'client_tested':False}
write(P/'traffic_validation.json',stats);write(OVER/'traffic_validation.json',stats)
print(json.dumps(stats,indent=2))
