"""Standalone v3.1 build. No terrain mutation, only validated new scripted actors."""
from planner import *
import zipfile,gzip,uuid,hashlib,shutil,subprocess,re,io,time
from PIL import Image,ImageDraw
BASE_SHA='48725085d201c20f76db2e2e7917bab55ac5c7e7788faa11718eb5d93af7ada1'
OUT='Aracaju_Living_City_v3.1.0.zip'
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(d if isinstance(d,str) else json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Build:
 def __init__(self,base,work):
  assert sha(base)==BASE_SHA
  self.z=zipfile.ZipFile(base);self.work=work;self.overlay=work/'overlay';self.root=self.overlay/PREFIX;self.pack=self.root/'datapacks/aracaju_living';self.F=self.pack/'data/living/function'
  self.source=json.loads((work/'osm_streets.json').read_text());self.one=json.loads(self.z.read(PREFIX+'arnis_one_world.json'));self.w=Terrain(self.z,work/'partial')
  assert abs(self.one['scale']-1)<1e-8
  for a in self.one['areas']:
   x,z=project(self.one,a['max_lat'],a['min_lon']);assert abs(x-a['min_x'])<1.1 and abs(z-a['min_z'])<1.1
  self.N=collections.defaultdict(list);self.routes=[];self.walks=[];self.signs=[];self.records=[];self.load=[];self.updates=[];self.oldpts=[];self.newpts=[];self.walkpts=[];self.counts=collections.Counter();self.skipped=[]
  for name in ('Traffic_routes.json','City_life_walk_routes.json'):
   for r in json.loads(self.z.read(name)):self.oldpts.extend([[f['x'],f['z']] for f in r['frames']])
  coast=json.loads(self.z.read('Coast_life_plan.json'))
  for r in coast['routes']:self.oldpts.extend([[f['x'],f['z']] for f in r['frames']])
  city=json.loads(self.z.read('City_life_plan.json'))
  for s in city['signals']:self.oldpts.extend(np.linspace(s['walk_start'],s['walk_end'],30).tolist())
  # Include existing moving paths and static landmark actors; terrain checks also inspect actual saved entities.
  self.old=cKDTree(self.oldpts);self.stopxy=np.array([project(self.one,s['lat'],s['lon']) for s in self.source['stops']]);self.stop_tree=cKDTree(self.stopxy)
  self.places=self.source['places'];self.placexy=np.array([project(self.one,s['lat'],s['lon']) for s in self.places]);self.place_tree=cKDTree(self.placexy) if len(self.places) else None
  self.place_ids=set();self.stop_ids=set()
  with zipfile.ZipFile(io.BytesIO(self.z.read(PREFIX+'resources.zip'))) as r:
   self.assets=set(r.namelist());assert r.testzip() is None
 def place_name(self,p,names):
  if self.place_tree:
   d,i=self.place_tree.query(p)
   if d<1250 and (name:=self.places[int(i)]['tags'].get('name')):return name
  return names[0] if names else 'Aracaju'
 def plan(self):
  candidates=loops(self.source,self.one);print('OSM directed street circuits:',len(candidates),flush=True);self.counts['source_closed_circuits']=len(candidates)
  groups=collections.defaultdict(list)
  for c in candidates:
   q=c['points'];p=c['center'];d=float(np.min(self.stop_tree.query(sample(q,4)[0])[0]));c['stop_dist']=d
   c['area']=self.place_name(p,c['names']);c['cell']=tuple(np.floor(p/850).astype(int))
   if self.old.query(q)[0].min()<7:continue
   groups[c['cell']].append(c)
  self.counts['candidate_geographic_cells']=len(groups)
  # One best nearby-stop candidate per cell on each pass; disperse before increasing local density.
  for cell,v in groups.items():v.sort(key=lambda c:(c['stop_dist']>16,c['stop_dist'] if c['stop_dist']<20 else 20, -min(c['length'],460)))
  ordered=[]
  for depth in range(10):
   layer=[v[depth] for v in groups.values() if len(v)>depth]
   layer.sort(key=lambda c:(c['stop_dist']>18, c['stop_dist'], -c['length']))
   ordered.extend(layer)
  filled=collections.Counter()
  for c in ordered[:560]:
   if len(self.routes)>=30:break
   cell=c['cell']
   if filled[cell]>=2:continue
   if self.counts['candidate_loops_tested']>=330:break
   existing=cKDTree(self.newpts) if self.newpts else None
   if existing and existing.query(c['points'])[0].min()<8.5:continue
   self.counts['candidate_loops_tested']+=1
   kinds=['car']
   if c['stop_dist']<18 and c['length']>=140 and self.counts['bus_routes']<12:kinds=['bus','car']
   # Shorter local circuits on residential streets suit the original cart model.
   elif not c['main_road'] and self.counts['cart_routes']<4 and self.counts['car_routes']>=4:kinds=['cart','car']
   chosen=None
   for kind in kinds:
    if chosen:break
    for sigma,offset in ((3.0,0),(2.0,0),(3.6,.65),(2.3,.65),(4.5,0)):
     q=points_for(c['points'],offset,sigma)
     try:r=validate(self.w,q,kind,self.old,existing)
     except (ValueError,TypeError) as e:
      print('Candidate rejected:',str(e)[:120],flush=True);continue
     if r:
      # No claims of actual bus line: only dwell near a mapped bus-stop node.
      if kind=='bus':
       frames=r['frames'];p=np.array([[f['x'],f['z']] for f in frames]);ds,idx=self.stop_tree.query(p)
       i=None
       for j in np.argsort(ds):
        sid=self.source['stops'][int(idx[j])]['id']
        if ds[j]<=15 and sid not in self.stop_ids:
         i=int(j);break
       if i is None:continue
       stop=self.source['stops'][int(idx[i])];r['source_stop']={'osm_node_id':stop['id'],'name':stop['tags'].get('name') or stop['tags'].get('ref') or 'Parada de ônibus','mapped_position':self.stopxy[int(idx[i])].tolist(),'distance_m':round(float(ds[i]),2),'dwell_seconds':6,'shelter_tag':stop['tags'].get('shelter')}
       r['frames']=frames[i:]+frames[:i];r['dwell_frames']=30;self.stop_ids.add(stop['id'])
      else:r['dwell_frames']=0
      r.update({'id':f'r{len(self.routes):02d}','kind':kind,'area':c['area'],'osm_way_ids':c['ways'],'street_names':c['names'],'source_center':[float(x) for x in c['center']],'source_length_m':round(c['length'],2),'source_oneway_respected':True,'smoothing_sigma_m':sigma,'right_offset_m':offset})
      chosen=r;break
   if chosen:
    self.routes.append(chosen);filled[cell]+=1;self.counts[chosen['kind']+'_routes']+=1
    self.newpts.extend([[f['x'],f['z']] for f in chosen['frames']])
    print('ACCEPT',chosen['id'],chosen['area'],chosen['kind'],chosen['length_m'],'m',chosen['footprint_cells'],'cells',chosen.get('source_stop',''),flush=True)
   if self.counts['candidate_loops_tested']%25==0:print('Progress',dict(self.counts),flush=True)
  assert len(self.routes)>=3,('Too few fully checked OSM routes',dict(self.counts))
  self.counts['geographic_cells_activated']=len(filled)
  # Safe walking back-and-forth on nearby unobstructed actual pavement.
  new=cKDTree(self.newpts)
  for r in self.routes:
   q=pedestrian(self.w,r,self.old,new,self.walkpts)
   if q:
    q.update({'id':'p'+r['id'][1:],'kind':'walker','area':r['area'],'near_route':r['id'],'dwell_frames':0})
    self.walks.append(q);self.walkpts.extend([[f['x'],f['z']] for f in q['frames']])
    print('WALK',q['id'],q['area'],q['length_m'],flush=True)
  # A pole at the mapped location is optional, only on suitable pavement and clear of all sweeps.
  for r in self.routes:
   if r['kind']!='bus':continue
   p=np.array(r['source_stop']['mapped_position']);fr=r['frames'][0];road=np.array([fr['x'],fr['z']])
   for dx,dz in sorted(((a,b) for a in np.arange(-2,2.1,1) for b in np.arange(-2,2.1,1)),key=lambda t:math.hypot(*t)):
    x,z=p+[dx,dz];xy=np.array([[x-.35,z-.35],[x+.35,z-.35],[x-.35,z+.35],[x+.35,z+.35]])
    H=[self.w.surface(int(a),int(b)) for a,b in np.floor(xy)]
    if not all(h[2] and h[1] in PAVE for h in H) or len({h[0] for h in H})!=1:continue
    y=H[0][0]+1.025
    if abs(y-fr['y'])>1.05 or min(new.query(xy)[0])<3.7 or min(self.old.query(xy)[0])<2.5:continue
    if self.walkpts and min(cKDTree(self.walkpts).query(xy)[0])<1.2:continue
    obs=self.w.old_objects(xy,[y])
    if obs and min(obs.query(xy)[0])<1.5:continue
    self.signs.append({'id':'s'+r['id'][1:],'route':r['id'],'pos':[float(x),y,float(z)],'yaw':fr['yaw'],'source_stop':r['source_stop'],'displacement_m':round(math.hypot(dx,dz),2)});break
  self.counts['surface_columns_checked']=self.w.lookups
  print('PLAN COMPLETE',len(self.routes),'vehicle routes',len(self.walks),'pedestrian routes',len(self.signs),'bus signs',flush=True)
 def fun(self,n,s):write(self.F/(n+'.mcfunction'),s.strip()+'\n')
 def display(self,name,model,p,yaw,kind,tags,seat=0,duration=4):
  assert 'assets/aracaju/items/'+model+'.json' in self.assets,model
  id=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v31/'+name)
  e={'id':T(8,'minecraft:item_display'),'UUID':T(11,id.bytes),'Pos':T(9,(6,list(map(float,p)))),'Rotation':T(9,(5,[float(yaw),0.])),
   'Motion':T(9,(6,[0.,0.,0.])),'Tags':T(9,(8,['aracaju_v31','live_'+kind]+tags)), 'NoGravity':T(1,1),'Invulnerable':T(1,1),
   'billboard':T(8,'fixed'),'view_range':T(5,1.35),'width':T(5,8.0 if seat else 2.2),'height':T(5,5.0 if seat else 3.2),'shadow_radius':T(5,.55 if seat else .12),
   'shadow_strength':T(5,.5),'teleport_duration':T(3,duration),'interpolation_duration':T(3,0),'item_display':T(8,'none'),
   'item':T(10,{'id':T(8,'minecraft:paper'),'count':T(3,1),'components':T(10,{'minecraft:item_model':T(8,'aracaju:'+model)})}),
   'transformation':T(10,{'translation':T(9,(5,[0.,-seat,0.])),'scale':T(9,(5,[4.,4.,4.])),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))})}
  k=math.floor(p[0]/16),math.floor(p[2]/16);self.N[k].append(e)
  row={'id':name,'uuid':str(id),'pos':list(p),'yaw':yaw,'kind':kind,'model':model,'tags':listv(e,'Tags')}
  self.records.append(row);return row
 def setmodel(self,model):
  return f'execute unless data entity @s {{item:{{components:{{"minecraft:item_model":"aracaju:{model}"}}}}}} run data modify entity @s item.components."minecraft:item_model" set value "aracaju:{model}"'
 def actor_route(self,r):
  id=r['id'];kind=r['kind'];moving=kind!='walker';seat={'car':.85,'bus':1.32,'cart':1.0,'walker':0}[kind]
  raw=r['frames'];dwell=r['dwell_frames'];frames=[raw[0]]*dwell+raw
  L=len(frames);r['frame_count']=L
  # Only safe synchronized same-direction vehicles, maximum 2 per circuit.
  n=1;q=np.array([[p['x'],p['z']] for p in frames])
  if kind=='car' and r['length_m']>=230 and np.min(np.linalg.norm(q-np.roll(q,L//2,axis=0),axis=1))>=22:n=2
  styles={'car':['car_blue','car_white','car_red','car_silver'],'bus':['bus_teal','bus_green'],'cart':['cart_0'],'walker':['city_person_'+str(int(id[1:])%5)+'_0']}[kind]
  lines=[];r['entities']=[]
  for j in range(n):
   i=L*j//n;p=frames[i];model=styles[(len(self.records)+j)%len(styles)]
   tags=['live_path_'+id,'live_phase'+str(j)]+(['live_vehicle'] if moving else [])
   rec=self.display(id+'/'+str(j),model,[p['x'],p['y']+seat,p['z']],p['yaw'],kind,tags,seat)
   r['entities'].append(rec);lines.append(f'execute if entity @s[tag=live_phase{j}] unless score @s live_frame matches 0..{L-1} run scoreboard players set @s live_frame {(i+1)%L}')
  items=[]
  for p in frames:
   x,y,z=p['x'],p['y']+seat,p['z']
   items.append({'x':f'{x:.3f}','y':f'{y:.3f}','z':f'{z:.3f}','yaw':f'{p["yaw"]:.2f}','bx':str(math.floor(x)),'by':str(math.floor(y)),'bz':str(math.floor(z))})
  ds=[f'data modify storage living:paths {id} set value []']
  for i in range(0,L,48):
   ds+=['data modify storage living:ctx batch set value '+json.dumps(items[i:i+48],separators=(',',':')),f'data modify storage living:paths {id} append from storage living:ctx batch[]']
  self.fun('data/'+id,'\n'.join(ds));self.load.append('function living:data/'+id)
  # Bus dwell uses repeated exact position and explicit boarding indicator.
  if dwell:lines += [f'execute if score @s live_frame matches 0..{dwell-1} run tag @s add live_waiting',f'execute unless score @s live_frame matches 0..{dwell-1} run tag @s remove live_waiting']
  lines += ['tag @s add live_current',f'data modify storage living:ctx route set value "{id}"','execute store result storage living:ctx i int 1 run scoreboard players get @s live_frame','function living:lookup with storage living:ctx',f'function living:{"step_vehicle" if moving else "step_walk"} with storage living:ctx point','tag @s remove live_current',f'execute if score @s live_frame matches {L}.. run scoreboard players set @s live_frame 0']
  if kind in ('walker','cart'):
   model=styles[0][:-1];lines+=['scoreboard players operation @s live_pose = @s live_frame','scoreboard players operation @s live_pose %= #four live_meta']
   for rng,j in [('0..1',0),('2..3',1)]:lines.append(f'execute if score @s live_pose matches {rng} run '+self.setmodel(model+str(j)))
  self.fun('route/'+id,'\n'.join(lines));self.updates.append(f'execute as @e[type=minecraft:item_display,tag=live_path_{id}] at @s run function living:route/{id}')
 def datapack(self):
  write(self.pack/'pack.mcmeta',{'pack':{'pack_format':61,'description':'Aracaju • Living City v3.1 (vanilla)'}})
  for n in ('tick','load'):write(self.pack/f'data/minecraft/tags/function/{n}.json',{'values':['living:'+n]})
  for r in self.routes+self.walks:self.actor_route(r)
  for s in self.signs:
   sid=s['id'];r=s['route'];rec=self.display(sid,'city_pole_0',s['pos'],s['yaw'],'stop',['live_sign_'+sid],duration=0);s['entity']=rec
   sel=f'@e[type=minecraft:item_display,tag=live_sign_{sid}]';bus=f'@e[type=minecraft:item_display,tag=live_path_{r},tag=live_waiting,distance=..16]'
   for condition,j in [('if',1),('unless',0)]:self.updates.append(f'execute as {sel} at @s {condition} entity {bus} run '+self.setmodel('city_pole_'+str(j)))
  self.fun('install','\n'.join(['scoreboard objectives add '+x for x in ('live_meta dummy','live_frame dummy','live_pose dummy','live_menu trigger','live_goto trigger','live_toggle trigger')]+['scoreboard players set #enabled live_meta 1','scoreboard players set #four live_meta 4','data modify storage living:meta installed set value 1b']))
  self.fun('load','execute unless data storage living:meta installed run function living:install\nscoreboard players set #clock live_meta 0\n'+ '\n'.join(self.load)+'\ndata remove storage living:ctx batch')
  self.fun('lookup','$data modify storage living:ctx point set from storage living:paths $(route)[$(i)]')
  self.fun('step_vehicle','$execute if loaded $(bx) $(by) $(bz) positioned $(x) $(y) $(z) unless entity @e[type=minecraft:item_display,tag=live_vehicle,tag=!live_current,distance=..9] run function living:move with storage living:ctx point')
  self.fun('step_walk','$execute if loaded $(bx) $(by) $(bz) run function living:move with storage living:ctx point')
  self.fun('move','$tp @s $(x) $(y) $(z) $(yaw) 0\nscoreboard players add @s live_frame 1')
  self.fun('tick','''scoreboard players enable @a live_menu
scoreboard players enable @a live_goto
scoreboard players enable @a live_toggle
execute as @a[scores={live_menu=1..}] run function living:menu
execute as @a[scores={live_goto=1..}] run function living:goto
execute as @a[scores={live_toggle=1}] run function living:pause
execute as @a[scores={live_toggle=2}] run function living:resume
scoreboard players set @a[scores={live_toggle=1..}] live_toggle 0
execute if score #enabled live_meta matches 1 run scoreboard players add #clock live_meta 1
execute if score #enabled live_meta matches 1 if score #clock live_meta matches 4.. run function living:update''')
  self.fun('update','scoreboard players set #clock live_meta 0\ntag @e[tag=live_current] remove live_current\n'+'\n'.join(self.updates))
  self.fun('pause','scoreboard players set #enabled live_meta 0\nsay Living City paused')
  self.fun('resume','scoreboard players set #enabled live_meta 1\nsay Living City active')
  menu=[{'text':'ARACAJU — CIDADE VIVA\n','color':'gold','bold':True},{'text':'Pausar / Pause\n','color':'yellow','clickEvent':{'action':'run_command','value':'/trigger live_toggle set 1'}},{'text':'Ativar / Resume\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger live_toggle set 2'}}]
  goto=[]
  for i,r in enumerate(self.routes,1):
   f=r['frames'][0];name=r['area'];label={'car':'Carros','bus':'Ônibus','cart':'Carroça'}[r['kind']]
   menu.append({'text':f'{name} — {label}\n','color':'aqua','clickEvent':{'action':'run_command','value':f'/trigger live_goto set {i}'}})
   goto.append(f'execute if score @s live_goto matches {i} run tp @s {f["x"]} {f["y"]+4} {f["z"]} {f["yaw"]} 35')
  self.fun('menu','scoreboard players set @s live_menu 0\ntellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':')))
  self.fun('goto','\n'.join(goto+['scoreboard players set @s live_goto 0']))
  # Existing global pause/resume also control new actors; original logic retained.
  traffic='datapacks/aracaju_traffic/data/traffic/function/'
  for verb in ('pause','resume'):
   path=traffic+verb+'.mcfunction'
   txt=self.z.read(PREFIX+path).decode();write(self.root/path,txt.rstrip()+f'\nfunction living:{verb}\n')
  path='datapacks/aracaju_explorer/data/aracaju/function/tour.mcfunction'
  txt=self.z.read(PREFIX+path).decode();prefix,body=txt.split('tellraw @s ',1);menu=json.loads(body)
  menu.insert(2,{'text':'Cidade viva / Living City v3.1\n','color':'green','clickEvent':{'action':'run_command','value':'/trigger live_menu'}})
  write(self.root/path,prefix+'tellraw @s '+json.dumps(menu,ensure_ascii=False,separators=(',',':'))+'\n')
  n,d=Reader(gzip.decompress(self.z.read(PREFIX+'level.dat'))).root();a=get(d,'Data');a['LevelName']=T(8,'Aracaju 1:1 — Living City v3.1.0');packs=listv(get(a,'DataPacks'),'Enabled');assert 'file/architecture' in packs;packs.append('file/aracaju_living')
  (self.root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 def merge(self):
  groups=collections.defaultdict(dict);preserved=0;unchanged=0
  for (cx,cz),entities in self.N.items():
   src=self.w.region(cx,cz,'entities');old=read_region_chunk(src,cx,cz)
   if old:n,d=Reader(old).root()
   else:n='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))}
   orig=list(listv(d,'Entities'));preserved+=len(orig);listv(d,'Entities').extend(entities);new=encode(n,d)
   check=listv(Reader(new).root()[1],'Entities');assert check[:len(orig)]==orig and [val(10,v) for v in check[len(orig):]]==[val(10,v) for v in entities]
   groups[(cx//32,cz//32)][cx%32+32*(cz%32)]=new
  for (rx,rz),up in groups.items():
   src=self.w.region(rx*32,rz*32,'entities');dst=self.root/'entities'/src.name;rewrite_region(src,up,dst)
   for i in range(1024):
    cx=rx*32+i%32;cz=rz*32+i//32;actual=read_region_chunk(dst,cx,cz)
    if i in up:assert actual==up[i]
    else:
     before=read_region_chunk(src,cx,cz);assert actual==before;unchanged+=int(before is not None)
  assert len({r['uuid'] for r in self.records})==len(self.records)
  self.counts.update({'original_entities_preserved_in_changed_chunks':preserved,'unchanged_original_entity_chunks':unchanged,'changed_entity_chunks':len(self.N),'changed_entity_regions':len(groups),'terrain_region_files_changed':0})
 def render(self):
  # Grounded geographic route map using actual accepted way geometry and positions.
  p=np.array([q for r in self.routes for q in [[f['x'],f['z']] for f in r['frames']]]);o=np.array(self.oldpts)
  p0=np.vstack([p,o]).min(axis=0)-200;p1=np.vstack([p,o]).max(axis=0)+200
  scale=min(1060/(p1[0]-p0[0]),1320/(p1[1]-p0[1]));width=1200;height=1500
  im=Image.new('RGB',(width,height),'#101e24');d=ImageDraw.Draw(im);d.text((36,30),'ARACAJU 1:1 | LIVING CITY v3.1',fill='#ffffff');d.text((36,53),'Actual validated routes in the saved world • OSM street topology',fill='#b9d1da')
  def pt(x,z):return (float((x-p0[0])*scale+50),float((z-p0[1])*scale+110))
  # Draw public source road ways at low contrast where in map bounds.
  for w in self.source['ways']:
   if len(w['coords'])<2:continue
   q=[project(self.one,b,a) for a,b in w['coords']];q=[pt(*a) for a in q]
   if any(0<x<width and 90<y<height-70 for x,y in q):d.line(q,fill='#304249',width=1)
  for r in self.routes:
   q=[pt(f['x'],f['z']) for f in r['frames']];color={'car':'#f8c64f','bus':'#65e7c7','cart':'#fc8c63'}[r['kind']]
   d.line(q+[q[0]],fill=color,width=3);x,y=q[0];d.ellipse((x-3,y-3,x+3,y+3),fill=color)
   d.text((x+4,y-8),r['id'],fill='white')
  d.text((36,height-60),'NEW:  gold cars    teal buses    coral carts | source roads dark gray',fill='white')
  p=self.overlay/'previews/Aracaju_v3.1_traffic_network.png';p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
  # Detail panels for representative circuits with original OSM geometry underneath.
  sel=[]
  for k in ('bus','car','cart'):
   if r:=next((r for r in self.routes if r['kind']==k),None):sel.append(r)
  if len(sel)==1:sel+=self.routes[1:3]
  im=Image.new('RGB',(720*len(sel),780),'#101e24');d=ImageDraw.Draw(im)
  for i,r in enumerate(sel):
   q=np.array([[f['x'],f['z']] for f in r['frames']]);lo=q.min(axis=0)-25;hi=q.max(axis=0)+25;s=min(650/(hi[0]-lo[0]),650/(hi[1]-lo[1]));left=i*720+24
   def p(x,z):return (left+(x-lo[0])*s,90+(z-lo[1])*s)
   d.text((left,24),r['area']+' | '+r['kind'].upper(),fill='white');d.text((left,46),f"{r['length_m']} m | {r['footprint_cells']} validated surface cells",fill='#bad1d7')
   for w in self.source['ways']:
    a=np.array([project(self.one,b,a) for a,b in w['coords']])
    if not len(a) or np.any(a.max(axis=0)<lo) or np.any(a.min(axis=0)>hi):continue
    # Avoid lines spilling into neighboring panels: only draw locally clipped segments.
    for u,v in zip(a,a[1:]):
     if np.all((u>=lo)&(u<=hi)) and np.all((v>=lo)&(v<=hi)):d.line([p(*u),p(*v)],fill='#4c656b',width=2)
   path=[p(*f) for f in q];d.line(path+[path[0]],fill='#65e7c7',width=5)
   x,y=path[0];d.ellipse((x-5,y-5,x+5,y+5),fill='#f8c64f')
   if r.get('source_stop'):
    x,y=p(*r['source_stop']['mapped_position']);d.ellipse((x-6,y-6,x+6,y+6),fill='#fff');d.text((x+8,y),'OSM bus stop',fill='white')
   d.text((left,747),'Teal: accepted voxel path  •  gold: start  •  white: mapped stop',fill='#b9d1da')
  im.save(self.overlay/'previews/Aracaju_v3.1_route_details.png')
 def run(self):
  self.plan();self.datapack();self.merge();self.render()
  self.counts.update({'new_vehicle_routes':len(self.routes),'new_road_vehicles':sum(len(r['entities']) for r in self.routes),'new_walking_routes':len(self.walks),'new_pedestrians':len(self.walks),'new_bus_stop_poles':len(self.signs),'new_entities':len(self.records),'new_road_metres':round(sum(r['length_m'] for r in self.routes),2),'new_walking_metres':round(sum(r['length_m'] for r in self.walks),2),'swept_road_footprint_samples':sum(r['swept_samples'] for r in self.routes),'validated_road_surface_cells':sum(r['footprint_cells'] for r in self.routes),'matched_osm_bus_stops':len(self.stop_ids),'distinct_named_areas':len({r['area'] for r in self.routes})})
  for kind in ('car','bus','cart'):self.counts['new_'+kind+'s']=sum(len(r['entities']) for r in self.routes if r['kind']==kind)
  report={'version':'v3.1.0','baseline_sha256':BASE_SHA,'source':self.source['provenance'],'stats':dict(self.counts),'old_route_frames_excluded':len(self.oldpts),'client_tested':False,'real_timetables_or_physics':False,'route_rules':'OSM road topology and one-way tags; closed circuits; fully sampled actual terrain, no pre-existing route overlap. Source bus stop matched with <=15m offset. No official transit routes or schedules implied.'}
  write(self.overlay/'Living_city_plan.json',{'routes':self.routes,'walkers':self.walks,'stops':self.signs,'entities':self.records,'report':report})
  write(self.overlay/'living_city_validation.json',report);write(self.work/'living_city_validation.json',report)
  shutil.copyfile(self.work/'osm_streets.json',self.overlay/'osm_streets.json');write(self.overlay/'OSM_STREET_SOURCE_LICENSE.txt','© OpenStreetMap contributors. Source road/stop data and derived route database under ODbL 1.0. https://www.openstreetmap.org/copyright\n')
  print('BUILD VERIFIED',json.dumps(report,ensure_ascii=False),flush=True)
  self.z.close()
def package(base,work):
 overlay=work/'overlay';out=work/OUT
 s=json.loads((work/'server_test_results.json').read_text());assert s['success']
 names=[f.relative_to(overlay).as_posix() for f in overlay.rglob('*') if f.is_file()]
 assert not any(n.startswith(PREFIX+'region/') or n==PREFIX+'resources.zip' for n in names)
 shutil.copyfile(base,out);subprocess.run(['zip','-q','-6',str(out.resolve()),*names],cwd=overlay,check=True)
 with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
  assert b.testzip() is None
  old={i.filename:i for i in a.infolist() if not i.is_dir()};new={i.filename:i for i in b.infolist() if not i.is_dir()};assert old.keys()<=new.keys()
  unchanged=terrain=0
  for n,i in old.items():
   if n not in names:assert (i.CRC,i.file_size)==(new[n].CRC,new[n].file_size),n;unchanged+=1
   if n.startswith(PREFIX+'region/') and n.endswith('.mca'):assert n not in names;terrain+=1
  assert terrain==1432
  for n in names:
   with b.open(n) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha(overlay/n)
 report={'archive':OUT,'bytes':out.stat().st_size,'sha256':sha(out),'archive_crc_passed':True,'unchanged_original_files':unchanged,'unchanged_terrain_regions':terrain,'resources_unchanged':True}
 assert report['bytes']<2_000_000_000;write(work/'release_validation.json',report);print('PACKAGE VERIFIED',json.dumps(report),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3])
 if op=='build':Build(b,w).run()
 else:package(b,w)
