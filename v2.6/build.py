"""v2.6 city life: functional signals, stop logic, walking displays, vanilla traders.
Build an overlay over v2.5 without altering any terrain region member."""
from pathlib import Path
import math,json,sys,uuid,gzip,zipfile,shutil,collections
import numpy as np
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v24'));from nbt import *
B=P.parent/'v24/package/saves/Aracaju Ultimate';PRE=P.parent/'v25/overlay/saves/Aracaju Ultimate'
O=P/'overlay';WOR=O/'saves/Aracaju Ultimate';PACK=WOR/'datapacks/aracaju_traffic';FUNC=PACK/'data/city/function';TF=PACK/'data/traffic/function'
F25=PRE/'datapacks/aracaju_traffic/data/traffic/function'
R=json.loads((P.parent/'v25/routes.json').read_text());routes={r['id']:r for r in R}
plan=json.loads((P/'street_plan.json').read_text());signals=plan['signals'];stops=plan['stops']
walks=json.loads((P/'walk_plan.json').read_text());geometry=json.loads((P/'model_geometry.json').read_text())
N=collections.defaultdict(list);records=[];world=World(B)
def write(p,s):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s if isinstance(s,str) else json.dumps(s,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
def fun(n,s):write(FUNC/(n+'.mcfunction'),s.strip()+'\n')
def tf(n,s):write(TF/(n+'.mcfunction'),s.strip()+'\n')
def uid(s):return uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v26/'+s)
def add(e,name):
 pos=listv(e,'Pos');id=uuid.UUID(bytes=get(e,'UUID'));N[(math.floor(pos[0]/16),math.floor(pos[2]/16))].append(e)
 rec={'id':name,'uuid':str(id),'entity':get(e,'id'),'pos':pos,'tags':listv(e,'Tags')}
 if get(e,'item'):rec['model']=get(get(get(e,'item'),'components'),'minecraft:item_model')
 records.append(rec);return rec
def display(name,model,x,y,z,yaw,tags,scale=(4.,4.,4.),duration=0,bright=False,width=5.,height=5.):
 e={'id':T(8,'minecraft:item_display'),'UUID':T(11,uid(name).bytes),'Pos':T(9,(6,[float(x),float(y),float(z)])),'Rotation':T(9,(5,[float(yaw),0.])), 'Motion':T(9,(6,[0.,0.,0.])), 'Tags':T(9,(8,['aracaju_v26']+tags)), 'NoGravity':T(1,1),'Invulnerable':T(1,1),'billboard':T(8,'fixed'),'view_range':T(5,1.55),'width':T(5,width),'height':T(5,height),'shadow_radius':T(5,0.12 if duration else 0.),'shadow_strength':T(5,.45),'teleport_duration':T(3,duration),'interpolation_duration':T(3,0),'item_display':T(8,'none'),'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:city_'+model)})}),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])), 'scale':T(9,(5,list(scale))), 'left_rotation':T(9,(5,[0.,0.,0.,1.])), 'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
 if bright:e['brightness']=T(10,{'block':T(3,15),'sky':T(3,15)})
 return add(e,name)
def point(fr):
 x,y,z,yaw=fr['x'],fr['y'],fr['z'],fr['yaw']
 return {'x':f'{x:.3f}','y':f'{y:.3f}','z':f'{z:.3f}','yaw':f'{yaw:.2f}','rev':f'{(yaw+360)%360-180:.2f}','bx':str(math.floor(x)),'by':str(math.floor(y)),'bz':str(math.floor(z))}
loadpaths=[]
def storepath(id,frames):
 l=['data modify storage city:paths '+id+' set value []']
 items=[point(f) for f in frames]
 for i in range(0,len(items),64):
  l.append('data modify storage city:ctx batch set value '+json.dumps(items[i:i+64],separators=(',',':')))
  l.append('data modify storage city:paths '+id+' append from storage city:ctx batch[]')
 fun('data/'+id,'\n'.join(l));loadpaths.append('function city:data/'+id)
def setmodel(selector,model):
 return f'execute as {selector} unless data entity @s {{item:{{components:{{"minecraft:item_model":"aracaju:city_{model}"}}}}}} run data modify entity @s item.components."minecraft:item_model" set value "aracaju:city_{model}"'
def clear(p,H,inside=False):
 x,z=p
 for dx,dz in ((0,0),(-.28,-.28),(-.28,.28),(.28,-.28),(.28,.28)):
  X,Z=math.floor(x+dx),math.floor(z+dz)
  try:
   if world.get(X,H,Z) in AIR|{'water','lava'} or any(world.get(X,y,Z) not in AIR for y in (H+1,H+2,H+3)):return False
  except ValueError:return False
 return True
def walk_display(id,fr,style,tags):
 return display(id,'person_'+str(style)+'_0',fr['x'],fr['y'],fr['z'],fr['yaw'],['city_person','city_style'+str(style)]+tags,duration=4,width=1.2,height=2.2)
walkdata=[];crossdata=[];init=[];updates=[]
# Signals follow staggered 36s cycles: 16s green, 2s amber, 18s red.
# Pedestrian crossing begins only in red after a 3s clearance period, and only if clear.
for idx,s in enumerate(signals):
 sid=s['id'];p=s['pole'];phase=(idx*23+10)%180
 model='signal_green' if phase<80 else 'signal_amber' if phase<90 else 'signal_red'
 sig=display('signal/'+sid,model,p['x'],p['y'],p['z'],s['yaw'],['city_signal','city_signal_'+sid],bright=True,height=4.2,width=1.0)
 a=np.array(s['walk_start']);b=np.array(s['walk_end']);u=np.array(s['u']);center=(a+b)/2
 display('zebra/'+sid,'zebra',*([float(center[0]),s['y'],float(center[1]),s['yaw']]),['city_zebra','city_zebra_'+sid],scale=(4*(s['width_m']-.85)/6,4.,4.),width=12.,height=.1)
 s['signal_uuid']=sig['uuid'];s['phase_initial']=phase
 init += [f'scoreboard players set #{sid} city_phase {phase}',f'scoreboard players set #pos_{sid} city_meta 0',f'scoreboard players set #dir_{sid} city_meta 1',f'scoreboard players set #active_{sid} city_meta 0']
 # Try two separate parallel walking lanes, otherwise single central lane.
 H=round(s['y']-1.015)
 def lane(A,B,delta):
  A=A+u*delta;B=B+u*delta
  return all(clear(q,H) for q in np.linspace(A,B,math.ceil(np.linalg.norm(B-A)/.19)+1))
 lanes=[(a,b,0)]
 if lane(a,b,.55) and lane(b,a,-.55):lanes=[(a,b,.55),(b,a,-.55)]
 elif not lane(a,b,0):lanes=[]
 s['pedestrians']=len(lanes)
 for j,(A,B2,delta) in enumerate(lanes):
  A=A+u*delta;B2=B2+u*delta
  yaw=math.degrees(math.atan2(-(B2-A)[0],(B2-A)[1]));style=(idx+j*2)%5
  frames=[{'x':float(q[0]),'y':H+1.02,'z':float(q[1]),'yaw':yaw} for q in np.linspace(A,B2,51)]
  path=sid+'p'+str(j);storepath(path,frames);rec=walk_display('crosswalk/'+path,frames[0],style,['city_cross','city_cross_'+path]);crossdata.append({'signal':sid,'path':path,'uuid':rec['uuid'],'frames':len(frames),'style':style})
  fun('cross_person/'+path,f'''data modify storage city:ctx route set value "{path}"
execute store result storage city:ctx i int 1 run scoreboard players get #pos_{sid} city_meta
function city:lookup with storage city:ctx
execute if score #dir_{sid} city_meta matches 1 run function city:cross_forward with storage city:ctx point
execute if score #dir_{sid} city_meta matches -1 run function city:cross_reverse with storage city:ctx point
scoreboard players operation @s city_frame = #pos_{sid} city_meta
scoreboard players operation @s city_anim = @s city_frame
scoreboard players operation @s city_anim %= #four city_meta
execute if score #active_{sid} city_meta matches 0 run scoreboard players set @s city_anim 0
function city:gait''')
 # Gates are tested using actual vehicle position near crossing, not decorative timers alone.
 X,Y,Z=s['x'],s['y']+.9,s['z']
 checks=[f'execute unless entity @e[type=minecraft:item_display,tag=city_signal_{sid}] run return 0']
 for e in (s['walk_start'],s['walk_end']):
  checks.append(f'execute unless loaded {math.floor(e[0])} {math.floor(s["y"])} {math.floor(e[1])} run return 0')
 for tag,rad in [('traffic_bus',5.0),('traffic_car',3.65),('traffic_cart',4.0)]:
  checks.append(f'execute positioned {X:.3f} {Y:.3f} {Z:.3f} if entity @e[type=minecraft:item_display,tag={tag},distance=..{rad}] run return 0')
 checks += [f'execute if score #pos_{sid} city_meta matches 0 run scoreboard players set #dir_{sid} city_meta 1',f'execute if score #pos_{sid} city_meta matches 50 run scoreboard players set #dir_{sid} city_meta -1',f'scoreboard players set #active_{sid} city_meta 1']
 fun('cross_start/'+sid,'\n'.join(checks))
 fun('cross_advance/'+sid,f'''scoreboard players operation #pos_{sid} city_meta += #dir_{sid} city_meta
execute if score #pos_{sid} city_meta matches ..0 run scoreboard players set #active_{sid} city_meta 0
execute if score #pos_{sid} city_meta matches 50.. run scoreboard players set #active_{sid} city_meta 0''')
 sel=f'@e[type=minecraft:item_display,tag=city_signal_{sid}]'
 lines=[f'scoreboard players add #{sid} city_phase 1',f'execute if score #{sid} city_phase matches 180.. run scoreboard players set #{sid} city_phase 0']
 for rng,model in [('0..79','signal_green'),('80..89','signal_amber'),('90..179','signal_red')]:
  lines.append(f'execute if score #{sid} city_phase matches {rng} run '+setmodel(sel,model))
 if lanes:
  lines.extend([f'execute if score #{sid} city_phase matches 105 run function city:cross_start/{sid}',f'execute if score #{sid} city_phase matches 105..154 if score #active_{sid} city_meta matches 1 run function city:cross_advance/{sid}'])
  for j in range(len(lanes)):
   path=sid+'p'+str(j);lines.append(f'execute as @e[type=minecraft:item_display,tag=city_cross_{path}] at @s unless score @s city_frame = #pos_{sid} city_meta run function city:cross_person/{path}')
 fun('signals/'+sid,'\n'.join(lines));updates.append('function city:signals/'+sid)
# Add active bus-stop shelters; the sign changes to EMBARQUE when a bus is in dwell.
for s in stops:
 id=s['id'];t=s['type'];s['dwell_updates']=30;s['dwell_seconds']=6.0
 stop=display('stop/'+id,t+'_0',s['x'],s['y'],s['z'],s['yaw'],['city_stop','city_stop_'+id],width=4.,height=3.)
 s['uuid']=stop['uuid']
 sel=f'@e[type=minecraft:item_display,tag=city_stop_{id}]'
 bus=f'@e[type=minecraft:item_display,tag=traffic_{s["route"]},tag=city_bus_waiting,distance=..8.5]'
 for cond,model in [('if',t+'_1'),('unless',t+'_0')]:
  updates.append(f'execute as {sel} at @s {cond} entity {bus} unless data entity @s {{item:{{components:{{"minecraft:item_model":"aracaju:city_{model}"}}}}}} run data modify entity @s item.components."minecraft:item_model" set value "aracaju:city_{model}"')
# Route function extensions: all old motion, keys and unique entity UUIDs preserved.
for r in R:
 id=r['id'];text=(F25/'route'/f'{id}.mcfunction').read_text()
 lines=[]
 if (s:=next((x for x in stops if x['route']==id),None)):
  gate=s['gate'];lines += [f'execute unless score @s traffic_frame matches {gate} run scoreboard players set @s city_wait 0',f'execute unless score @s traffic_frame matches {gate} run tag @s remove city_bus_waiting',f'execute if score @s traffic_frame matches {gate} unless score @s city_wait matches 0.. run scoreboard players set @s city_wait 0',f'execute if score @s traffic_frame matches {gate} unless score @s city_wait matches 30.. run tag @s add city_bus_waiting',f'execute if score @s traffic_frame matches {gate} unless score @s city_wait matches 30.. run scoreboard players add @s city_wait 1',f'execute if score @s traffic_frame matches {gate} unless score @s city_wait matches 30.. run return 0','tag @s remove city_bus_waiting']
 if (s:=next((x for x in signals if x['route']==id),None)):
  lines.append(f'execute if score @s traffic_frame matches {s["gate"]} if score #{s["id"]} city_phase matches 80..179 run return 0')
 if lines:tf('route/'+id,text.replace('tag @s add traffic_current','\n'.join(lines)+'\ntag @s add traffic_current',1))
# New independent promenades. Where safe, split opposing walkers into lanes;
# otherwise use a single walker. Check full loop before placing two.
for w in walks:
 path=w['id'];fr=w['frames'];count=1;lane=None
 if w['walkers']==2:
  candidate=[]
  for f in fr:
   t=math.radians(f['yaw']);x=f['x']+.42*math.cos(t);z=f['z']+.42*math.sin(t)
   candidate.append(dict(f,x=x,z=z))
  if all(clear((f['x'],f['z']),round(f['y']-1.02)) for f in candidate):
   q=np.array([[f['x'],f['z']] for f in candidate]);q2=np.roll(q,len(q)//2,axis=0)
   if np.min(np.linalg.norm(q-q2,axis=1))>=.75:count=2;lane=candidate
 if lane:fr=lane
 w['walkers']=count;w['frames']=fr
 storepath(path,fr);L=len(fr);phases=[round(L*i/count)%L for i in range(count)]
 lines=[]
 for j,phase in enumerate(phases):
  style=(len(walkdata)+j)%5
  rec=walk_display('walk/'+path+'/'+str(j),fr[phase],style,['city_promenade','city_walk_'+path,'city_phase'+str(j)])
  walkdata.append({'path':path,'area':w['area'],'phase':phase,'uuid':rec['uuid'],'style':style})
  lines.append(f'execute if entity @s[tag=city_phase{j}] unless score @s city_frame matches 0..{L-1} run scoreboard players set @s city_frame {(phase+1)%L}')
 lines += [f'data modify storage city:ctx route set value "{path}"','execute store result storage city:ctx i int 1 run scoreboard players get @s city_frame','function city:lookup with storage city:ctx','function city:walk_step with storage city:ctx point',f'execute if score @s city_frame matches {L}.. run scoreboard players set @s city_frame 0']
 fun('walk/'+path,'\n'.join(lines));updates.append(f'execute as @e[type=minecraft:item_display,tag=city_walk_{path}] at @s run function city:walk/{path}')
fun('lookup','$data modify storage city:ctx point set from storage city:paths $(route)[$(i)]')
fun('cross_forward','$execute if loaded $(bx) $(by) $(bz) run tp @s $(x) $(y) $(z) $(yaw) 0')
fun('cross_reverse','$execute if loaded $(bx) $(by) $(bz) run tp @s $(x) $(y) $(z) $(rev) 0')
fun('walk_step','$execute if loaded $(bx) $(by) $(bz) run function city:walk_move with storage city:ctx point')
fun('walk_move','''$tp @s $(x) $(y) $(z) $(yaw) 0
scoreboard players add @s city_frame 1
scoreboard players operation @s city_anim = @s city_frame
scoreboard players operation @s city_anim %= #four city_meta
function city:gait''')
gait=[]
for i in range(5):
 for rng,j in [('0..1',0),('2..3',1)]:
  model='person_'+str(i)+'_'+str(j)
  gait.append(f'execute if entity @s[tag=city_style{i}] if score @s city_anim matches {rng} unless data entity @s {{item:{{components:{{"minecraft:item_model":"aracaju:city_{model}"}}}}}} run data modify entity @s item.components."minecraft:item_model" set value "aracaju:city_{model}"')
fun('gait','\n'.join(gait))
# Native AI merchants with actual vanilla trade offers. Public stalls only.
merchants=[]
trade_roles=[('Feirante de frutas','farmer',[('apple',4),('melon_slice',5),('sweet_berries',5)]),('Pescador','fisherman',[('cod',4),('salmon',3),('tropical_fish',2)]),('Artesã de cerâmica','mason',[('flower_pot',3),('terracotta',5),('decorated_pot',1)]),('Padeiro','farmer',[('bread',5),('cookie',8),('pumpkin_pie',3)]),('Vendedora de flores','shepherd',[('sunflower',3),('poppy',5),('pink_tulip',4)]),('Artesão de tecidos','shepherd',[('white_wool',5),('yellow_wool',4),('blue_carpet',6)]),('Vendedor de especiarias','farmer',[('cocoa_beans',6),('sugar',8),('beetroot',5)]),('Verdureira','farmer',[('carrot',5),('potato',6),('beetroot',5)])]
old_citizens=json.loads((P.parent/'v25/overlay/Traffic_citizens.json').read_text())
occupied=[(v['pos'][0],v['pos'][2]) for v in old_citizens]
display_points=[]
for cx in range((5967-28)//16,(5967+28)//16+1):
 for cz in range((-11632-28)//16,(-11632+28)//16+1):
  name=f'r.{cx//32}.{cz//32}.mca';src=PRE/'entities'/name if (PRE/'entities'/name).exists() else B/'entities'/name
  raw=read_region_chunk(src,cx,cz)
  if raw:
   for e in listv(Reader(raw).root()[1],'Entities'):
    pos=listv(e,'Pos')
    if get(e,'id') in ('minecraft:block_display','minecraft:item_display') and len(pos)==3 and -1576.5<=pos[1]<=-1573.5:display_points.append([pos[0],pos[2]])
dt=cKDTree(display_points) if display_points else None
for i,(label,profession,items) in enumerate(trade_roles):
 candidates=[]
 for x in range(5967-19,5967+20):
  for z in range(-11632-19,-11632+20):
   p=(x+.5,z+.5)
   if not clear(p,-1577,True) or not all(math.dist(p,q)>=3.4 for q in occupied):continue
   if dt and dt.query(p)[0]<1.05:continue
   # stay near centre aisles but outside the middle of crossing walkers
   if min(abs(x-5967),abs(z+11632))<1:continue
   score=abs(x-5967)+abs(z+11632)
   candidates.append((score,p))
 if not candidates:break
 _,(x,z)=min(candidates);occupied.append((x,z))
 recipes=[]
 for item,count in items:
  recipes.append({'buy':T(10,{'id':T(8,'minecraft:emerald'),'count':T(3,1)}),'sell':T(10,{'id':T(8,'minecraft:'+item),'count':T(3,count)}),'uses':T(3,0),'maxUses':T(3,1024),'rewardExp':T(1,0),'xp':T(3,0),'priceMultiplier':T(5,0.),'specialPrice':T(3,0),'demand':T(3,0)})
 name='merchant/'+str(i)
 e={'id':T(8,'minecraft:villager'),'UUID':T(11,uid(name).bytes),'Pos':T(9,(6,[x,-1576.,z])),'Rotation':T(9,(5,[float(i*45),0.])), 'Motion':T(9,(6,[0.,0.,0.])), 'Tags':T(9,(8,['aracaju_v26','city_merchant'])), 'PersistenceRequired':T(1,1),'Invulnerable':T(1,1),'Age':T(3,0),'Xp':T(3,1),'NoAI':T(1,0),'CustomName':T(8,json.dumps({'text':label},ensure_ascii=False)),'VillagerData':T(10,{'type':T(8,'minecraft:savanna'),'profession':T(8,'minecraft:'+profession),'level':T(3,2)}),'Offers':T(10,{'Recipes':T(9,(10,recipes))})}
 rec=add(e,name);merchants.append({'uuid':rec['uuid'],'name':label,'pos':rec['pos'],'offers':items})
# Accessible trigger menu and verified teleport destinations. Traffic pause freezes all life clocks.
objs=['city_phase dummy','city_meta dummy','city_frame dummy','city_anim dummy','city_wait dummy','city_menu trigger','city_goto trigger']
fun('install','\n'.join(['scoreboard objectives add '+v for v in objs]+['scoreboard players set #four city_meta 4']+init+['data modify storage city:meta installed set value 1b']))
fun('load','execute unless data storage city:meta installed run function city:install\nfunction city:load_paths')
fun('load_paths','\n'.join(loadpaths+['data remove storage city:ctx batch']))
fun('update','\n'.join(updates))
menu=[{'text':'ARACAJU • CIDADE VIVA\n','color':'gold','bold':True},{'text':'Bus stops / Pontos de ônibus\n','color':'green'}];goto=[]
names={'caranguejo':'Passarela do Caranguejo','arcos':'Arcos da Orla','pitu':'Pitú com Pirão da Eliane','oceanario':'Oceanário','icone':'Ícone / Grageru','aruana':'Aruanã Eco Praia Hotel','mercado':'Mercados Centrais','centro':'Centro','mirante':'Mirante da 13 de Julho','farol':'Farol da Coroa do Meio','aeroporto':'Aeroporto','santo':'Santo Antônio'}
for i,s in enumerate(stops,1):
 menu.append({'text':names.get(s['area'],s['area'])+' — ônibus\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':f'/trigger city_goto set {i}'}})
 goto.append(f'execute if score @s city_goto matches {i} run tp @s {s["x"]} {s["y"]:.3f} {s["z"]} {s["yaw"]} 0')
menu.append({'text':'\nSemáforos / Traffic lights\n','color':'green'})
for i,s in enumerate(signals,101):
 menu.append({'text':names.get(s['area'],s['area'])+' — semáforo\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':f'/trigger city_goto set {i}'}})
 p=s['pole'];goto.append(f'execute if score @s city_goto matches {i} run tp @s {p["x"]} {p["y"]:.3f} {p["z"]} {s["yaw"]} 0')
fun('goto','\n'.join(goto+['scoreboard players set @s city_goto 0']))
fun('menu','scoreboard players set @s city_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':')))
fun('player_tick','''scoreboard players enable @a city_menu
scoreboard players enable @a city_goto
execute as @a[scores={city_menu=1..}] run function city:menu
execute as @a[scores={city_goto=1..}] run function city:goto''')
tf('load',(F25/'load.mcfunction').read_text()+'\nfunction city:load')
tf('tick',(F25/'tick.mcfunction').read_text()+'\nfunction city:player_tick')
tf('update',(F25/'update.mcfunction').read_text().replace('scoreboard players set #clock traffic_meta 0','scoreboard players set #clock traffic_meta 0\nfunction city:update',1))
oldmenu=(F25/'menu.mcfunction').read_text();prefix,body=oldmenu.split('tellraw @s ',1);msg=json.loads(body);msg.insert(2,{'text':'Cidade viva / Living city\n','color':'green','underlined':True,'clickEvent':{'action':'run_command','value':'/trigger city_menu'}});tf('menu',prefix+'tellraw @s '+json.dumps(msg,ensure_ascii=False,separators=(',',':')))
write(PACK/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 1:1 • city life and traffic v2.6'}})
# Entity region updates merged against v2.5. Verify preservation byte-for-byte for unaffected chunks.
groups=collections.defaultdict(dict);original=0;unchanged=0
for (cx,cz),entities in N.items():
 name=f'r.{cx//32}.{cz//32}.mca';src=PRE/'entities'/name if (PRE/'entities'/name).exists() else B/'entities'/name
 old=read_region_chunk(src,cx,cz)
 if old:n,d=Reader(old).root()
 else:n='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))}
 orig=list(listv(d,'Entities'));original+=len(orig)
 listv(d,'Entities').extend(entities);new=encode(n,d);assert listv(Reader(new).root()[1],'Entities')[:len(orig)]==orig
 groups[(cx//32,cz//32)][cx%32+32*(cz%32)]=new
for (rx,rz),up in groups.items():
 name=f'r.{rx}.{rz}.mca';src=PRE/'entities'/name if (PRE/'entities'/name).exists() else B/'entities'/name;dst=WOR/'entities'/name;rewrite_region(src,up,dst)
 for i in range(1024):
  cx=rx*32+i%32;cz=rz*32+i//32;actual=read_region_chunk(dst,cx,cz)
  if i in up:assert actual==up[i]
  else:
   before=read_region_chunk(src,cx,cz);assert actual==before;unchanged+=int(before is not None)
assert len({r['uuid'] for r in records})==len(records)
# Add new assets to the entire embedded v2.5 resource pack.
res=WOR/'resources.zip';res.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(PRE/'resources.zip',res)
with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as z:
 names=set(z.namelist())
 for p in (P/'resource_overlay').rglob('*'):
  if p.is_file():
   n=p.relative_to(P/'resource_overlay').as_posix();assert n not in names;z.write(p,n)
with zipfile.ZipFile(res) as z:assert z.testzip() is None
n,d=Reader(gzip.open(PRE/'level.dat').read()).root();data=get(d,'Data');data['LevelName']=T(8,'Aracaju 1:1 — City Life Edition v2.6')
with gzip.open(WOR/'level.dat','wb') as f:f.write(encode(n,d))
# Link new city life menu from original tour while preserving its prior destinations.
tour=PRE/'datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=tour.read_text();m=json.loads(txt.split('tellraw @s ',1)[1]);m.insert(3,{'text':'Cidade viva / City life\n','color':'green','underlined':True,'clickEvent':{'action':'run_command','value':'/trigger city_menu'}});write(WOR/'datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction','tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
stats={'base_release':'v2.5.0','minecraft_java':'1.21.4','mods_required':False,'signals':len(signals),'zebra_crossings':len(signals),'stops':len(stops),'shelters':sum(s['type']=='shelter' for s in stops),'compact_stop_poles':sum(s['type']=='pole' for s in stops),'promenade_routes':len(walks),'promenade_metres':round(sum(w['length_m'] for w in walks),1),'promenade_walkers':len(walkdata),'crosswalk_walkers':len(crossdata),'merchants':len(merchants),'merchant_offers':sum(len(v['offers']) for v in merchants),'new_models':len(geometry),'new_cuboids':sum(len(v) for v in geometry.values()),'new_entities':len(records),'old_entities_preserved_in_changed_chunks':original,'changed_entity_chunks':len(N),'changed_entity_regions':len(groups),'unchanged_nonempty_entity_chunks_verified':unchanged,'terrain_region_files_changed':0,'client_tested':False,'live_server_tested':False}
write(O/'City_life_plan.json',{'signals':signals,'stops':stops,'promenades':walkdata,'crosswalk_people':crossdata,'merchants':merchants,'entities':records})
write(O/'City_life_walk_routes.json',walks);write(P/'city_validation.json',stats);write(O/'city_validation.json',stats)
print(json.dumps(stats,indent=2))
