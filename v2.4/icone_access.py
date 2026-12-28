"""Connect fictional tower interiors with two simple indoor access shafts.
The support column and ladder are placed only in an empty common stack of rooms."""
from nbt import *
import json
W=World('package/saves/Aracaju Ultimate')
V=json.loads(Path('manual_validation.json').read_text())
occupied=set()
for cx in range(4305//16,4364//16+1):
 for cz in range(-8028//16,-7999//16+1):
  raw=read_region_chunk(W.region(cx,cz,'entities'),cx,cz)
  if raw:
   for e in listv(Reader(raw).root()[1],'Entities'):
    if 'icone_fictional_interiors' not in listv(e,'Tags'):continue
    x,y,z=listv(e,'Pos');occupied.add((math.floor(x),math.floor(z)))
levels=list(range(-1575,-1541,3));shafts=[]
def free_stack(x,z):
 if any((x+dx,z+dz) in occupied for dx in [-1,0,1] for dz in [-1,0,1]):return False
 for y in levels:
  if W.get(x,y-1,z)!='white_concrete' or W.get(x,y,z) not in AIR or W.get(x,y+1,z) not in AIR:return False
 return True
for xa,xb in [(4310,4331),(4341,4360)]:
 done=False
 for x in range(xa,xb):
  for z in range(-8025,-8001):
   if not free_stack(x,z):continue
   for dx,dz,facing in [(1,0,'west'),(-1,0,'east'),(0,1,'north'),(0,-1,'south')]:
    bx,bz=x+dx,z+dz;ax,az=x-dx,z-dz
    if not free_stack(bx,bz) or not free_stack(ax,az):continue
    # Keep all existing floor outlets and top cap. Create support and shaft,
    # including replacement of internal slabs at intervening floor heights.
    for y in range(levels[0],levels[-1]+2):
     W.set(bx,y,bz,'white_concrete')
     W.set(x,y,z,'ladder',{'facing':facing,'waterlogged':'false'})
    shafts.append({'ladder_x':x,'ladder_z':z,'bottom':levels[0],'top':levels[-1]+1,'levels':len(levels)})
    done=True;break
   if done:break
  if done:break
if shafts:
 rec=W.write('shaft_stage');V['icone_indoor_shafts']=shafts
 V['manual_shaft_terrain_chunks']=sum(k=='region' for k,*_ in rec)
else:
 V['icone_indoor_shafts']=[]
Path('manual_validation.json').write_text(json.dumps(V,indent=2));print('shafts',shafts)
