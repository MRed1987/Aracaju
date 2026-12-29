"""Small original geometry attached to the new physical facades, never occupying a portal."""
import math,collections
from PIL import Image
PALETTE={'white':(242,236,218),'stone':(180,174,156),'cream':(218,204,173),'dark':(77,81,75),'bronze':(143,124,70),'blue':(58,99,150),'gold':(222,181,64),'green':(54,118,66),'glass':(142,178,180)}
AIR={'air','cave_air','void_air','light'}
def details(k,b,world):
 G=collections.defaultdict(list);supports=collections.defaultdict(set)
 # There is no ornamental collision in a portal: every cuboid is backed by a masonry or glass cell.
 def add(group,u,h,x0,y0,x1,y1,color,depth=.12):
  for v in (0,1):
   X,Y,Z=b.world(u,h,v);q=world.get(X,Y,Z)
   if q not in AIR:break
  else:return
  if q in ('red_carpet','birch_fence') or 'stairs' in q:return
  if world.get(X,Y,Z+1) not in AIR:return
  assert 0<=x0<x1<=1 and 0<=y0<y1<=1
  G[group].append(([X+x0,Y+y0,Z+1.005],[X+x1,Y+y1,Z+1.005+depth],color));supports[group].add((X,Y,Z,q))
 def bands(group,u,h,col='white'):
  for y in (.16,.42,.68):add(group,u,h,.04,y,.96,y+.09,col,.13)
 def flutes(group,u,h):
  for x in (.12,.44,.76):add(group,u,h,x,.04,x+.10,.96,'cream',.13)
 def mullion(group,u,h):
  add(group,u,h,.44,0,.56,1,'dark',.06);add(group,u,h,0,.46,1,.54,'bronze',.07)
  for a in (0,.87):add(group,u,h,a,0,a+.13,1,'cream',.09)
 W=b.w
 for u in range(W):
  for h in range(1,23):
   q=world.get(*b.world(u,h,0));q1=world.get(*b.world(u,h,1))
   f=q if q not in AIR else q1
   # Only structural, physical facade materials; each one metre band is anchored.
   if 'glass' in f:
    mullion(f'window_{u}_{h//4}',u,h)
   elif f=='quartz_pillar' and h in range(2,12):
    flutes(f'pilaster_{u}_{h//4}',u,h)
   elif f in ('polished_diorite','smooth_quartz','smooth_sandstone') and h in ((12,13,14,15,16) if k=='palacio' else (9,10,14,15,18,19)):
    if h in (13,14,15) and k=='palacio' and u%2==0:
     add(f'cornice_{u//4}_{h}',u,h,.18,.12,.82,.36,'stone',.19)
     add(f'cornice_{u//4}_{h}',u,h,.08,.56,.92,.72,'white',.12)
    elif h in (12,13,14,15) or (k=='salvador' and h in (9,10,15,18,19)):
     bands(f'cornice_{u//4}_{h}',u,h)
 # Original Portuguese/Brazilian inspired geometric crest and flag cloth, restrained size and only on masonry.
 if k=='palacio':
  for u in (W//2-1,W//2):
   for j in range(3):
    add('central_crest',u,17,.12+j*.23,.18,.27+j*.23,.76,'bronze',.17)
  for i,u in enumerate((W//2-5,W//2+4)):
   add('flag_'+str(i),u,15,.07,.07,.18,.96,'bronze',.20)
   add('flag_'+str(i),u,15,.18,.48,.96,.91,'green' if i==0 else 'blue',.21)
   add('flag_'+str(i),u,15,.35,.59,.78,.80,'gold' if i==0 else 'white',.22)
 rows=[]
 for group,parts in G.items():
  if not parts:continue
  p=[(min(a[i] for a,_,_ in parts)+max(bb[i] for _,bb,_ in parts))/2 for i in range(3)]
  cells=set()
  for a,bb,c in parts:
   for x in range(math.floor(a[0]+1e-5),math.ceil(bb[0]-1e-5)):
    for y in range(math.floor(a[1]+1e-5),math.ceil(bb[1]-1e-5)):
     for z in range(math.floor(a[2]+1e-5),math.ceil(bb[2]-1e-5)):cells.add((x,y,z))
  assert all(world.get(*c) in AIR for c in cells)
  rows.append({'site':k,'id':k+'_'+group,'pos':p,'parts':parts,'support_cells':sorted(supports[group]),'air_cells':sorted((*c,world.get(*c)) for c in cells)})
 return rows
