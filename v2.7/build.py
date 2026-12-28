"""Build the standalone Coast & São João edition from the exact published v2.6 ZIP.
The build selects open areas from the actual Anvil world and never overwrites terrain.
Only validated entities, a new bundled vanilla datapack, resource models, and docs are added."""
from pathlib import Path
import math,sys,uuid,json,zipfile,shutil,gzip,collections,hashlib,subprocess,argparse
import numpy as np
from planner import *
import models
P=Path(__file__).resolve().parent
BASE_SHA='154039ce7e20d531ae06aaa553dbcc0a80e6d84eb88fc39931911d7fb70fd7e0'
OUTNAME='Aracaju_Ultimate_Coast_Festival_v2.7.zip'
def write(p,s):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s if isinstance(s,str) else json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):
 with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Build:
 def __init__(self,archive,out):
  self.z=zipfile.ZipFile(archive);self.A=Path(archive);self.O=Path(out);self.O.mkdir(parents=True,exist_ok=True)
  self.overlay=self.O/'overlay';self.W=self.overlay/'saves/Aracaju Ultimate';self.pack=self.W/'datapacks/aracaju_coast';self.func=self.pack/'data/coast/function'
  self.src=ZipWorld(self.z,self.O/'base_partial');self.N=collections.defaultdict(list);self.records=[];self.routes=[];self.scenery=[];self.festival=[];self.guests=[];self.merchants=[];self.lights=[];self.dest={};self.maps={};self.stats=collections.Counter();self.skipped=[]
  prev=P.parent/'v2.5/routes.json'
  if not prev.exists():prev=P.parent/'previous/v2.5/routes.json'
  self.roads=json.loads(prev.read_text());self.walks=json.loads(self.z.read('City_life_walk_routes.json'));self.old=[e['pos'] for e in json.loads(self.z.read('City_life_plan.json'))['entities']]
  self.geo,self.palette=models.build(self.O/'resource_overlay')
  self.loadpaths=[];self.updates=[]
 def fun(self,n,s):write(self.func/(n+'.mcfunction'),s.strip()+'\n')
 def add(self,e,name,area,kind,model=None):
  pos=listv(e,'Pos');key=(math.floor(pos[0]/16),math.floor(pos[2]/16));ident=uuid.UUID(bytes=get(e,'UUID'));self.N[key].append(e)
  v={'id':name,'uuid':str(ident),'entity':get(e,'id'),'pos':pos,'yaw':listv(e,'Rotation')[0],'area':area,'kind':kind,'tags':listv(e,'Tags')}
  if model:v['model']=model
  self.records.append(v);return v
 def display(self,name,model,p,yaw,area,kind,tags=(),duration=0,bright=False,width=5.,height=5.):
  ident=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v27/'+name)
  if not model.startswith('city_'):model='coast_'+model
  e={'id':T(8,'minecraft:item_display'),'UUID':T(11,ident.bytes),'Pos':T(9,(6,list(map(float,p)))),'Rotation':T(9,(5,[float(yaw),0.])),
   'Motion':T(9,(6,[0.,0.,0.])),'Tags':T(9,(8,['aracaju_v27','coast_'+kind]+list(tags))), 'NoGravity':T(1,1),'Invulnerable':T(1,1),
   'billboard':T(8,'fixed'),'view_range':T(5,1.30),'width':T(5,width),'height':T(5,height),'shadow_radius':T(5,.12 if duration else 0.),'shadow_strength':T(5,.35),
   'teleport_duration':T(3,duration),'interpolation_duration':T(3,0),'item_display':T(8,'none'),
   'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:'+model)})}),
   'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[4.,4.,4.])),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  if bright:e['brightness']=T(10,{'block':T(3,15),'sky':T(3,15)})
  return self.add(e,name,area,kind,model)
 def setmodel(self,selector,m):
  if not m.startswith('city_'):m='coast_'+m
  return 'execute as '+selector+' unless data entity @s {item:{components:{"minecraft:item_model":"aracaju:'+m+'"}}} run data modify entity @s item.components."minecraft:item_model" set value "aracaju:'+m+'"'
 def storepath(self,id,frames):
  l=['data modify storage coast:paths '+id+' set value []']
  items=[{'x':f'{f["x"]:.3f}','y':f'{f["y"]:.3f}','z':f'{f["z"]:.3f}','yaw':f'{f["yaw"]:.2f}','bx':str(math.floor(f['x'])),'by':str(math.floor(f['y'])),'bz':str(math.floor(f['z']))} for f in frames]
  for i in range(0,len(items),48):
   l.append('data modify storage coast:ctx batch set value '+json.dumps(items[i:i+48],separators=(',',':')))
   l.append('data modify storage coast:paths '+id+' append from storage coast:ctx batch[]')
  self.fun('data/'+id,'\n'.join(l));self.loadpaths.append('function coast:data/'+id)
 def route(self,r,count=1):
  id=r['id'];f=r['frames'];L=len(f);assert L>=12 and count in (1,2)
  self.storepath(id,f);records=[];lines=[]
  for j in range(count):
   i=L*j//count;fr=f[i];model=r['model'];kind=r['kind']
   rec=self.display('route/'+id+'/'+str(j),model,[fr['x'],fr['y'],fr['z']],fr['yaw'],r['area'],kind,['coast_path_'+id,'coast_phase_'+str(j)],duration=4,
    width=6.5 if kind=='boat' else 2.3,height=5.0 if kind=='boat' else 2.5)
   records.append(rec);lines.append(f'execute if entity @s[tag=coast_phase_{j}] unless score @s coast_frame matches 0..{L-1} run scoreboard players set @s coast_frame {(i+1)%L}')
  lines += ['data modify storage coast:ctx route set value "'+id+'"','execute store result storage coast:ctx i int 1 run scoreboard players get @s coast_frame','function coast:lookup with storage coast:ctx','function coast:step with storage coast:ctx point',f'execute if score @s coast_frame matches {L}.. run scoreboard players set @s coast_frame 0']
  if r['kind'] in ('bike','beach_walk','dance'):
   lines+=['scoreboard players operation @s coast_pose = @s coast_frame','scoreboard players operation @s coast_pose %= #four coast_meta']
   m0=r['model'];m1=m0[:-1]+'1'
   lines += ['execute if score @s coast_pose matches 0..1 run '+self.setmodel('@s',m0),'execute if score @s coast_pose matches 2..3 run '+self.setmodel('@s',m1)]
  self.fun('route/'+id,'\n'.join(lines));self.updates.append('execute as @e[type=minecraft:item_display,tag=coast_path_'+id+'] at @s run function coast:route/'+id)
  r['entities']=records;self.routes.append(r);self.stats['route_'+r['kind']]+=1;self.stats['moving_'+r['kind']]+=count
  return records
 def guest(self,name,area,p,yaw,style):
  m=f'guest_{style%4}_0';rec=self.display(name,m,p,yaw,area,'guest',['coast_guest_style'+str(style%4)],duration=0,width=1.1,height=1.6)
  self.guests.append(rec);self.stats['seated_guests']+=1;return rec
 def scene(self,area,kind,model,p,yaw=0,bright=False):
  rec=self.display('scene/'+area+'/'+str(len(self.scenery)),model,p,yaw,area,kind,bright=bright,width=8,height=4.5)
  self.scenery.append(rec);self.stats[kind]+=1
  return rec
 def beach(self,s):
  count=0
  for j in range(7 if s.name=='aruana' else 5):
   pos=s.place_disk({SAND},2.4,sep=2.1,nearWater=True)
   if not pos:break
   color=('coral','blue','teal')[j%3];yaw=(j*90)%360
   self.scene(s.name,'beach_groups','beach_'+color,pos,yaw)
   # seat one guest on the deck-chair, not a random free-standing visitor.
   t=math.radians(yaw);dx=-1.05;dz=.42;px=pos[0]+math.cos(t)*dx-math.sin(t)*dz;pz=pos[2]+math.sin(t)*dx+math.cos(t)*dz
   self.guest('beach_guest/'+s.name+'/'+str(j),s.name,[px,pos[1]-.12,pz],yaw,j)
   if s.name not in self.dest:self.dest[s.name]=pos
   count+=1
  for j in range(3):
   pos=s.place_disk({SAND},1.1,sep=2.0,nearWater=True,head=3)
   if not pos:break
   self.scene(s.name,'beach_towels','towel_'+('coral','blue','teal')[j],pos,90*j)
  r=s.circuit('beach_walk',0)
  if r:self.route(r,count=2 if r['length_m']>=40 else 1);self.dest.setdefault(s.name,[r['frames'][0][k] for k in ('x','y','z')])
  if not count:self.skipped.append({'area':s.name,'feature':'beach groups','reason':'no checked flat, clear sand footprint'})
 def festival_scene(self,s,plan):
  a=np.array([plan['x'],plan['z']]);u=np.array(plan['u']);v=np.array(plan['v']);y=plan['y'];L=plan['half_width'];D=plan['half_depth'];yaw=plan['yaw'];name=s.name
  def pt(x,z):p=a+x*u+z*v;return [float(p[0]),y,float(p[1])]
  self.scene(name,'festival_stages','stage',pt(0,-D+2.0),yaw,True)
  self.scene(name,'festival_stalls','stall_milho',pt(-L+1.6,D-1.6),yaw+180)
  self.scene(name,'festival_stalls','stall_comidas',pt(L-1.6,D-1.6),yaw+180)
  # Strings of pennants over each side, outside the dance area.
  self.scene(name,'festival_bunting','bunting',pt(-L+1.25,0),yaw+90)
  self.scene(name,'festival_bunting','bunting',pt(L-1.25,0),yaw+90)
  for X in (-L+1.0,L-1.0):
   for Z in (-D+1,D-1):
    p=pt(X,Z);self.scene(name,'festival_lamps','lamp',p,yaw,True)
    # True vanilla invisible light blocks, installed only into checked air in loaded chunks.
    q=[math.floor(p[0]),math.floor(p[1]+3.0),math.floor(p[2])]
    if self.src.get(*q)=='air':self.lights.append(q)
  # Dancing couples with gentle circular motion. The whole square was checked at block level.
  for j,x in enumerate((-2.5,2.5) if L>=7 else (-1.9,1.9)):
   center=pt(x,.25);q=ellipse(center[0],center[2],1.2,1.0,yaw*math.pi/180)
   frames,length=frames_from_points(q,y,.17)
   r={'id':'dance_'+name+'_'+str(j),'area':name,'kind':'dance','frames':frames,'length_m':length,'swept_samples':plan['checked_samples'],'model':'dance_0'}
   self.route(r,count=1)
  # Merchants are genuine vanilla villagers and offer Minecraft goods, not custom payment systems.
  for j,x in enumerate((-L+1.6,L-1.6)):
   pos=pt(x,D-3.1)
   self.merchant('festival/'+name+'/'+str(j),name,pos,yaw+180,'Feirante de São João' if j==0 else 'Comidas típicas',[('cookie',8),('bread',5),('pumpkin_pie',3)] if j==0 else [('cake',1),('carrot',6),('baked_potato',5)])
  self.festival.append(plan);self.dest['festival_'+name]=pt(0,D-2.0)
 def merchant(self,name,area,pos,yaw,label,offers):
  recipes=[]
  for item,count in offers:recipes.append({'buy':T(10,{'id':T(8,'minecraft:emerald'),'count':T(3,1)}),'sell':T(10,{'id':T(8,'minecraft:'+item),'count':T(3,count)}),'uses':T(3,0),'maxUses':T(3,1024),'rewardExp':T(1,0),'xp':T(3,0),'priceMultiplier':T(5,0.),'specialPrice':T(3,0),'demand':T(3,0)})
  e={'id':T(8,'minecraft:villager'),'UUID':T(11,uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v27/'+name).bytes),'Pos':T(9,(6,list(map(float,pos)))),'Rotation':T(9,(5,[float(yaw),0.])), 'Motion':T(9,(6,[0.,0.,0.])),'Tags':T(9,(8,['aracaju_v27','coast_merchant'])),'PersistenceRequired':T(1,1),'Invulnerable':T(1,1),'Age':T(3,0),'Xp':T(3,1),'NoAI':T(1,1),'CustomName':T(8,json.dumps({'text':label},ensure_ascii=False)),'VillagerData':T(10,{'type':T(8,'minecraft:savanna'),'profession':T(8,'minecraft:farmer'),'level':T(3,2)}),'Offers':T(10,{'Recipes':T(9,(10,recipes))})}
  rec=self.add(e,name,area,'merchant');rec['offers']=offers;self.merchants.append(rec);self.stats['festival_merchants']+=1
 def plan(self):
  beach={'caranguejo','arcos','oceanario','aruana','ilha'}
  bike={'caranguejo','arcos','oceanario','aruana','mirante','sementeira','por_do_sol','centro'}
  boats={'ilha','por_do_sol','aruana','caranguejo','arcos','oceanario'}
  fest={'arcos','caranguejo','centro','mercado'}
  # Prefer festival on the Atalaia waterfront. Add at most two compact squares, never infer an official event layout.
  order=['arcos','caranguejo','aruana','ilha','por_do_sol','oceanario','pitu','mercado','centro','mirante','sementeira']
  for name in order:
   print('Planning',name,flush=True)
   s=Surface(self.src,name,240 if name in beach|boats else 160,self.roads,self.walks,self.old)
   if name in fest and len(self.festival)<2:
    p=s.festival()
    if p:self.festival_scene(s,p)
    else:self.skipped.append({'area':name,'feature':'festival','reason':'no safe flat open public-looking square'})
   if name in beach:self.beach(s)
   if name in boats:
    for j in range(2 if name in ('ilha','por_do_sol','aruana') else 1):
     r=s.circuit('boat',(j+len(self.routes))%3)
     if not r:break
     # unique route id even if the model variant repeats
     r['id']='boat_'+name+'_'+str(j);rec=self.route(r)[0];self.dest.setdefault('water_'+name,rec['pos'])
    if not any(r['kind']=='boat' and r['area']==name for r in self.routes):self.skipped.append({'area':name,'feature':'boat','reason':'no nonintersecting checked water route'})
   if name in bike:
    r=s.circuit('bike',len(self.routes)%3) or s.circuit('bike',len(self.routes)%3,True)
    if r:
     self.route(r,count=2 if r['length_m']>=65 else 1);self.dest.setdefault('bike_'+name,[r['frames'][0][k] for k in ('x','y','z')])
    else:self.skipped.append({'area':name,'feature':'bike','reason':'no safe nonintersecting level paved loop'})
   if name in ('aruana','pitu'):
    seats=seat_entities(self.src,name)
    # Only use existing seat cushions. Alternating seats preserve restaurant visual space.
    for i,seat in enumerate(seats[::2][:12]):
     rec=self.guest('restaurant/'+name+'/'+str(i),name,[seat[k] for k in ('x','y','z')],seat['yaw'],i)
     self.stats['restaurant_guests']+=1;self.dest.setdefault('restaurant_'+name,rec['pos'])
    if not seats:self.skipped.append({'area':name,'feature':'restaurant guests','reason':'no matching original clear seat cushion'})
   self.stats['measured_block_columns']+=s.size*s.size;self.stats['raw_footprint_checks']+=s.checks
   self.maps[name]={'g':s.g,'h':s.h,'x0':s.x0,'z0':s.z0,'cx':s.cx,'cz':s.cz}
   self.src.chunks.clear()
   print('PLANNED',name,'entities',len(self.records),'routes',len(self.routes),'festival squares',len(self.festival),flush=True)
 def datapack(self):
  write(self.pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju 1:1 • Coast & São João v2.7 — vanilla activity'}})
  write(self.pack/'data/minecraft/tags/function/load.json',{'values':['coast:load']})
  write(self.pack/'data/minecraft/tags/function/tick.json',{'values':['coast:tick']})
  self.fun('install','\n'.join(['scoreboard objectives add '+x for x in ('coast_meta dummy','coast_frame dummy','coast_pose dummy','coast_menu trigger','coast_goto trigger','coast_toggle trigger')]+['scoreboard players set #four coast_meta 4','scoreboard players set #clock coast_meta 0','scoreboard players set #gestures coast_meta 0','scoreboard players set #active coast_meta 1','data modify storage coast:meta installed set value 1b']))
  self.fun('load','execute unless data storage coast:meta installed run function coast:install\nfunction coast:load_paths')
  self.fun('load_paths','\n'.join(self.loadpaths+['data remove storage coast:ctx batch']))
  self.fun('lookup','$data modify storage coast:ctx point set from storage coast:paths $(route)[$(i)]')
  self.fun('step','$execute if loaded $(bx) $(by) $(bz) run function coast:move with storage coast:ctx point')
  self.fun('move','$tp @s $(x) $(y) $(z) $(yaw) 0\nscoreboard players add @s coast_frame 1')
  self.fun('tick','''function coast:player_tick
execute if score #active coast_meta matches 1 run scoreboard players add #clock coast_meta 1
execute if score #active coast_meta matches 1 if score #clock coast_meta matches 4.. run function coast:update''')
  gestures=['scoreboard players add #gestures coast_meta 1','execute if score #gestures coast_meta matches 40.. run scoreboard players set #gestures coast_meta 0']
  for j in range(4):
   for k,rng in [(0,'0..29'),(1,'30..39')]:gestures.append('execute if score #gestures coast_meta matches '+rng+' run '+self.setmodel('@e[type=minecraft:item_display,tag=coast_guest_style'+str(j)+']',f'guest_{j}_{k}'))
  lights=[f'execute if loaded {x} {y} {z} if block {x} {y} {z} minecraft:air run setblock {x} {y} {z} minecraft:light[level=14] keep' for x,y,z in self.lights]
  self.fun('ensure_lights','\n'.join(lights) if lights else '# no safe empty light positions')
  self.fun('update','\n'.join(['scoreboard players set #clock coast_meta 0','function coast:ensure_lights']+self.updates+gestures))
  self.fun('pause','scoreboard players set #active coast_meta 0\nsay Coast & São João animations paused.')
  self.fun('resume','scoreboard players set #active coast_meta 1\nsay Coast & São João animations resumed.')
  menu=[{'text':'ARACAJU • PRAIA E SÃO JOÃO\n','color':'gold','bold':True},{'text':'Pause animation\n','color':'yellow','clickEvent':{'action':'run_command','value':'/trigger coast_toggle set 1'}},{'text':'Resume animation\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger coast_toggle set 2'}}]
  names={'caranguejo':'Passarela do Caranguejo','arcos':'Arcos da Orla','pitu':'Pitú com Pirão da Eliane','oceanario':'Oceanário','aruana':'Aruanã Eco Praia Hotel','mercado':'Mercados Centrais','centro':'Centro','mirante':'Mirante da 13 de Julho','ilha':'Ilha dos Namorados','por_do_sol':'Orla Pôr do Sol','sementeira':'Parque da Sementeira'}
  goto=[]
  for i,(k,p) in enumerate(self.dest.items(),1):
   prefix='Praia / ' if k in names else 'São João / ' if k.startswith('festival_') else 'Restaurante / ' if k.startswith('restaurant_') else 'Bicicletas / ' if k.startswith('bike_') else 'Barcos / '
   area=k if k in names else k.split('_',1)[1]
   # Water viewpoints use creative-flight height two meters above the route surface.
   y=p[1]+(2.0 if k.startswith('water_') else .15)
   menu.append({'text':prefix+names.get(area,area)+'\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':'/trigger coast_goto set '+str(i)}})
   goto.append(f'execute if score @s coast_goto matches {i} run tp @s {p[0]:.3f} {y:.3f} {p[2]:.3f}')
  self.fun('menu','scoreboard players set @s coast_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':')))
  self.fun('goto','\n'.join(goto+['scoreboard players set @s coast_goto 0']))
  self.fun('player_tick','''scoreboard players enable @a coast_menu
scoreboard players enable @a coast_goto
scoreboard players enable @a coast_toggle
execute as @a[scores={coast_menu=1..}] run function coast:menu
execute as @a[scores={coast_goto=1..}] run function coast:goto
execute as @a[scores={coast_toggle=1}] run function coast:pause
execute as @a[scores={coast_toggle=2}] run function coast:resume
scoreboard players set @a[scores={coast_toggle=1..}] coast_toggle 0''')
 def merge_entities(self):
  groups=collections.defaultdict(dict);preserved=0;unchanged=0
  for (cx,cz),entities in self.N.items():
   src=self.src.region(cx,cz,'entities');old=read_region_chunk(src,cx,cz)
   if old:n,d=Reader(old).root()
   else:n='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))}
   orig=list(listv(d,'Entities'));preserved+=len(orig)
   listv(d,'Entities').extend(entities);new=encode(n,d)
   assert listv(Reader(new).root()[1],'Entities')[:len(orig)]==orig
   groups[(cx//32,cz//32)][cx%32+32*(cz%32)]=new
  for (rx,rz),up in groups.items():
   src=self.src.region(rx*32,rz*32,'entities');dst=self.W/'entities'/src.name;rewrite_region(src,up,dst)
   for i in range(1024):
    cx=rx*32+i%32;cz=rz*32+i//32;actual=read_region_chunk(dst,cx,cz)
    if i in up:assert actual==up[i]
    else:
     before=read_region_chunk(src,cx,cz);assert actual==before;unchanged+=int(before is not None)
  assert len({r['uuid'] for r in self.records})==len(self.records)
  self.stats.update({'old_entities_preserved_in_changed_chunks':preserved,'unchanged_nonempty_entity_chunks_verified':unchanged,'changed_entity_chunks':len(self.N),'changed_entity_regions':len(groups),'terrain_region_files_changed':0})
 def resource_and_level(self):
  res=self.W/'resources.zip';res.parent.mkdir(exist_ok=True,parents=True);res.write_bytes(self.z.read('saves/Aracaju Ultimate/resources.zip'))
  with zipfile.ZipFile(res,'a',zipfile.ZIP_DEFLATED) as z:
   names=set(z.namelist())
   for p in (self.O/'resource_overlay').rglob('*'):
    if p.is_file():
     n=p.relative_to(self.O/'resource_overlay').as_posix();assert n not in names;z.write(p,n)
  with zipfile.ZipFile(res) as z:assert z.testzip() is None
  n,d=Reader(gzip.decompress(self.z.read('saves/Aracaju Ultimate/level.dat'))).root();data=get(d,'Data');data['LevelName']=T(8,'Aracaju 1:1 — Coast & São João Edition v2.7')
  enabled=listv(get(data,'DataPacks'),'Enabled');assert 'file/aracaju_coast' not in enabled;enabled.append('file/aracaju_coast')
  with gzip.open(self.W/'level.dat','wb') as f:f.write(encode(n,d))
  rel='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction';txt=self.z.read('saves/Aracaju Ultimate/'+rel).decode();prefix,body=txt.split('tellraw @s ',1);m=json.loads(body)
  m.insert(3,{'text':'Praia e São João / Coast & festival\n','color':'gold','underlined':True,'clickEvent':{'action':'run_command','value':'/trigger coast_menu'}})
  write(self.W/rel,prefix+'tellraw @s '+json.dumps(m,ensure_ascii=False,separators=(',',':'))+'\n')
 def save(self):
  self.stats.update({'new_models':len(self.geo),'new_cuboids':sum(len(v) for v in self.geo.values()),'new_entities':len(self.records),'festival_squares':len(self.festival),'new_route_length_m':round(sum(r['length_m'] for r in self.routes),1),'festival_trade_offers':sum(len(e['offers']) for e in self.merchants),'real_light_positions':len(self.lights)})
  stats=dict(self.stats);stats.update({'base_sha256':BASE_SHA,'minecraft_java':'1.21.4','mods_required':False,'client_tested':False,'live_server_tested':False,'skipped_sites':self.skipped})
  result={'stats':stats,'routes':self.routes,'festival':self.festival,'scenery':self.scenery,'guests':self.guests,'merchants':self.merchants,'entities':self.records,'destinations':self.dest,'lights':self.lights}
  write(self.overlay/'Coast_life_plan.json',result);write(self.O/'coast_validation.json',stats);write(self.overlay/'coast_validation.json',stats)
  print('BUILD VALIDATION',json.dumps(stats,ensure_ascii=False),flush=True)
  return result
 def run(self):
  self.plan()
  # Fail safely rather than advertise a new edition with missing core functionality.
  assert self.stats['moving_boat']>=1,'No checked boat route found'
  assert self.stats['moving_bike']>=1,'No checked bicycle route found'
  assert self.stats['beach_groups']>=1,'No safe beach group found'
  assert self.festival,'No safe festival site found'
  self.datapack();self.merge_entities();self.resource_and_level();result=self.save()
  from preview import render
  render(self.maps,self.geo,self.palette,result,self.overlay/'previews')
  self.z.close();return result
def package(base,work):
 work=Path(work);overlay=work/'overlay';out=work/OUTNAME
 # Refuse to package a build not server-validated; test script writes report into overlay.
 test=json.loads((overlay/'coast_server_test_results.json').read_text());assert test['success'] is True
 stats=json.loads((overlay/'coast_validation.json').read_text());stats['live_server_tested']=True;write(overlay/'coast_validation.json',stats)
 plan=json.loads((overlay/'Coast_life_plan.json').read_text());plan['stats']=stats;write(overlay/'Coast_life_plan.json',plan)
 files=[p.relative_to(overlay).as_posix() for p in sorted(overlay.rglob('*')) if p.is_file()]
 assert not any('/region/' in x for x in files)
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-1',str(out.resolve()),*files],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as old,zipfile.ZipFile(out) as new:
  assert new.testzip() is None
  a={i.filename:i for i in old.infolist() if not i.is_dir()};b={i.filename:i for i in new.infolist() if not i.is_dir()}
  assert a.keys()<=b.keys();unchanged=0;regions=0
  for name,i in a.items():
   if name not in files:
    assert (i.CRC,i.file_size)==(b[name].CRC,b[name].file_size),name;unchanged+=1
   if '/region/' in name and name.endswith('.mca'):
    assert (i.CRC,i.file_size)==(b[name].CRC,b[name].file_size);regions+=1
  for name in files:assert new.read(name)==(overlay/name).read_bytes(),name
 digest=sha(out);report={'archive':out.name,'bytes':out.stat().st_size,'sha256':digest,'unchanged_original_files':unchanged,'unchanged_terrain_regions':regions,'archive_crc_passed':True,'overlay_files':len(files)}
 write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--package',action='store_true');a=p.parse_args()
 if sha(a.base)!=BASE_SHA:raise SystemExit('Input v2.6 SHA-256 mismatch; refusing to alter world.')
 if a.package:package(a.base,a.work)
 else:Build(a.base,a.work).run()
