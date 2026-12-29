"""Attached original sub-block architectural geometry on verified clear space."""
import math,collections
PALETTE={'white':(242,236,218),'stone':(181,175,161),'cream':(218,204,173),'dark':(61,74,80),'bronze':(143,124,70),'blue':(55,94,153),'gold':(222,181,64),'green':(54,118,66),'glass':(142,178,180),'grey':(167,173,170)}
AIR={'air','cave_air','void_air','light'}
def details(k,b,world):
 G=collections.defaultdict(list);supports=collections.defaultdict(set)
 def add(group,u,h,l,y0,r,y1,color,depth=.12):
  if u not in b.fronts:return
  front=b.fronts[u]
  for v in (front,front+1):
   X,Y,Z=b.world(u,h,v);q=world.get(X,Y,Z)
   if q not in AIR:break
  else:return
  if q in ('red_carpet','birch_fence') or 'stairs' in q:return
  face=X+1 if b.east else X
  outside=X+b.front_dir
  if world.get(outside,Y,Z) not in AIR:return
  assert 0<=l<r<=1 and 0<=y0<y1<=1
  loz,hiz=(Z+l,Z+r) if b.east else (Z+1-r,Z+1-l)
  lo,hi=(face+.005,face+.005+depth) if b.east else (face-.005-depth,face-.005)
  G[group].append(([lo,Y+y0,loz],[hi,Y+y1,hiz],color));supports[group].add((X,Y,Z,q))
 def bands(group,u,h,col='white'):
  for y in (.16,.42,.68):add(group,u,h,.04,y,.96,y+.09,col,.13)
 def flutes(group,u,h):
  for x in (.12,.44,.76):add(group,u,h,x,.04,x+.10,.96,'cream',.13)
 def mullion(group,u,h):
  add(group,u,h,.44,0,.56,1,'dark',.06);add(group,u,h,0,.46,1,.54,'blue' if b.east else 'bronze',.07)
  for a in (0,.87):add(group,u,h,a,0,a+.13,1,'cream' if b.east else 'white',.09)
 for u in range(b.first,b.last+1):
  for h in range(1,20):
   if u not in b.fronts:continue
   f=b.fronts[u];q=world.get(*b.world(u,h,f));q1=world.get(*b.world(u,h,f+1));n=q if q not in AIR else q1
   if 'glass' in n:mullion(f'window_{u}_{h//4}',u,h)
   elif n=='quartz_pillar' and 2<=h<=12:flutes(f'pilaster_{u}_{h//4}',u,h)
   elif n in ('smooth_quartz','calcite','polished_diorite') and h in (1,6,7,12,13,14,15,16,17):
    if h in (13,14,15):
     if u%2==0:add(f'dentil_{u//4}_{h}',u,h,.18,.12,.82,.36,'stone',.19)
     add(f'cornice_{u//4}_{h}',u,h,.04,.62,.96,.78,'white',.12)
    elif h in (1,6,7,12,16,17):bands(f'band_{u//4}_{h}',u,h,'cream' if b.east else 'white')
 # Individual relief squares on the symmetrical central upper masonry pediment.
 for u in range(b.mid-3,b.mid+4):
  for h in (16,17):
   add('pediment_'+str(h),u,h,.18,.18,.82,.82,'stone',.10)
   add('pediment_'+str(h),u,h,.30,.30,.70,.70,'cream',.17)
 rows=[]
 for group,parts in G.items():
  if not parts:continue
  p=[(min(a[i] for a,_,_ in parts)+max(bb[i] for _,bb,_ in parts))/2 for i in range(3)]
  cells=set()
  for a,bb,c in parts:
   for x in range(math.floor(a[0]+1e-5),math.ceil(bb[0]-1e-5)):
    for y in range(math.floor(a[1]+1e-5),math.ceil(bb[1]-1e-5)):
     for z in range(math.floor(a[2]+1e-5),math.ceil(bb[2]-1e-5)):cells.add((x,y,z))
  assert all(world.get(*c) in AIR for c in cells),(group,cells)
  rows.append({'site':k,'id':k+'_'+group,'pos':p,'parts':parts,'support_cells':sorted(supports[group]),'air_cells':sorted((*c,world.get(*c)) for c in cells)})
 return rows
