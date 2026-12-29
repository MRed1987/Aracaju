"""Small native frontage improvements restricted to verified pedestrian surfaces."""
import math,collections
from design import AIR,steps
PAVE={'polished_andesite','polished_diorite','smooth_stone','stone_bricks','cobblestone','cracked_stone_bricks','polished_granite','polished_granite_slab'}
GRASS={'grass_block','dirt'}
RETIRE={'v12_museu','v13_museu','historic37_museu','historic37_alfandega'}
def frontage(k,b,world,plan,entities):
 def get(x,y,z):return plan.get((x,y,z),(None,{}))[0] or world.get(x,y,z)
 def put(x,y,z,n,p=None):plan[(x,y,z)]=(n,p or {})
 def unoccupied(x,y,z):
  return all(math.hypot(e['pos'][0]-(x+.5),e['pos'][2]-(z+.5))>2.7 for e in entities if not RETIRE.intersection(e['tags']) and abs(e['pos'][1]-y)<4)
 changed=[];objects=[];ports=[]
 museum=b.east;g=b.ground;ground=g-1 if museum else g
 # Real pavement continuation from each entrance to the existing pedestrian surface.
 for port in b.ports:
  x,y,z=port['outside'];d=b.front_dir
  count=5 if museum else 3
  for i in range(1,count+1):
   X=x+i*d
   for dz in (-1,0,1):
    Z=z+dz
    q=get(X,ground,Z)
    if q not in PAVE|GRASS or not all(get(X,ground+j,Z) in AIR for j in (1,2,3)) or not unoccupied(X,ground,Z):continue
    if museum and q not in PAVE:continue
    n='polished_diorite' if i in (1,count) or dz==0 else 'polished_andesite'
    put(X,ground,Z,n);changed.append((X,ground,Z))
  route=[]
  for i in range(1,count+1):
   X=x+i*d;assert get(X,ground,z) in PAVE|GRASS and get(X,ground+1,z) in AIR and get(X,ground+2,z) in AIR,(k,'blocked approach',X,z,get(X,ground,z),get(X,ground+1,z))
   route.append([X,ground+1,z])
  ports.append({'label':port['label'],'path':route})
 # Small, clear side pockets only. Avoid the central route and existing tree trunks, monuments and signals.
 cand=([(6127,-10524),(6128,-10511),(6129,-10525),(6129,-10512)] if museum else [(6012,-11461),(6012,-11439),(6011,-11458),(6011,-11437)])
 for x,z in cand:
  if len(objects)>=2:break
  seq=[(x,z+j) for j in range(3)]
  if any((X,Z) in b.cols or not unoccupied(X,ground,Z) or get(X,ground,Z) not in (PAVE if museum else PAVE|GRASS) or not all(get(X,ground+j,Z) in AIR for j in (1,2,3)) for X,Z in seq):continue
  # At least one neighboring side of the entire bench must retain 2 m of clear frontage.
  if not any(all(get(X+sgn*j,ground+h,Z) in AIR and get(X+sgn*j,ground,Z) in PAVE|GRASS for X,Z in seq for j in (1,2) for h in (1,2)) for sgn in (-1,1)):continue
  for X,Z in seq:put(X,ground+1,Z,'dark_oak_stairs',steps('east' if museum else 'west'));changed.append((X,ground+1,Z))
  objects.append({'type':'native visitor bench','positions':[[X,ground+1,Z] for X,Z in seq]})
 # Planters are low native blocks with persistent leaves, set apart from active passage.
 for x,z in ([(6128,-10526),(6128,-10508),(6129,-10527),(6129,-10509)] if museum else [(6012,-11464),(6012,-11435),(6011,-11463),(6011,-11434)]):
  if sum(o['type']=='native planter' for o in objects)>=2:break
  if (x,z) in b.cols or not unoccupied(x,ground,z) or get(x,ground,z) not in (PAVE if museum else PAVE|GRASS):continue
  if not all(get(x,ground+h,z) in AIR for h in (1,2,3)):continue
  if any(math.hypot(x-X,z-Z)<2 for p in ports for X,Y,Z in p['path']):continue
  if not any(all(get(x+d,ground+j,z) in AIR for j in (1,2)) and get(x+d,ground,z) in PAVE|GRASS for d in (-1,1)):continue
  put(x,ground+1,z,'cut_sandstone');put(x,ground+2,z,'azalea_leaves',{'distance':'7','persistent':'true','waterlogged':'false'})
  changed.extend([(x,ground+1,z),(x,ground+2,z)]);objects.append({'type':'native planter','positions':[[x,ground+1,z],[x,ground+2,z]]})
 return {'paved_or_furnished_cells':sorted(set(changed)),'visitor_objects':objects,'verified_approaches':ports}
