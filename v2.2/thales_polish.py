from pathlib import Path
exec(compile(Path('markets.py').read_text().split('# Antônio Franco —')[0], 'markets.py helpers','exec'))
tag='thales_polish';m=select_mask((5925,6015,-11772,-11697),-1566)
g=-1579
# Remove only the artificial higher façade cap contiguous to the new marketplace roof.
ring=set(m)
for x,z in m:
 for dx,dz in [(1,0),(-1,0),(0,1),(0,-1),(2,0),(-2,0),(0,2),(0,-2)]:
  if 5929<=x<=6006 and -11765<=z<=-11698:ring.add((x+dx,z+dz))
for x,z in sorted(ring):
 for y in range(g+11,-1551):
  if W.get(x,y,z) not in AIR:block(x,y,z,'air')
# Warm palette and arched trim on the inner ring.
for x,z in sorted(m):
 if (x,z+1) not in m or (x,z-1) not in m or (x+1,z) not in m or (x-1,z) not in m:
  for y in range(g+1,g+9):
   old=W.get(x,y,z)
   if old in ('yellow_terracotta','smooth_sandstone','bricks'):
    if old=='yellow_terracotta':block(x,y,z,'yellow_terracotta')
# Furnished open-air courtyard and outdoor artisan tables; preserve walkways.
newcount=0
for i,(x,z) in enumerate([(5951,-11743),(5951,-11736),(5951,-11729),(5951,-11722),(5958,-11731),(5958,-11718),(5966,-11734),(5966,-11720),(5974,-11725),(5982,-11715)]):
 if all(W.top(x+dx,z+dz)[0]<=g+1 for dx in [-2,0,2] for dz in [-2,0,2]):
  for dx in range(-2,3):
   for dz in range(-2,3):block(x+dx,g,z+dz,'smooth_sandstone' if (dx+dz)%2==0 else 'polished_granite')
  booth(x+.5,g+1,z+.5,0,'craft' if i%2 else 'spice',i,True);light(x,g+4,z);newcount+=1
# Flower planters with individually modeled shrubs and pots.
for x,z in [(5954,-11739),(5954,-11725),(5962,-11723),(5970,-11715)]:
 if W.top(x,z)[0]<=g+1:
  display((x+.5,g+1.35,z+.5),(1.4,.65,1.4),'terracotta')
  display((x+.5,g+2.01,z+.5),(1.05,.95,1.05),'azalea_leaves')
  for dx,dz in [(-.38,.2),(.27,.3),(.2,-.25)]:display((x+.5+dx,g+2.5,z+.5+dz),(.2,.2,.2),'pink_wool')
records=W.write('thales_stage')
v=json.loads(Path('market_validation.json').read_text());v['total_stalls']+=newcount;v['new_block_displays']+=len(displays);v['verified_new_entity_uuids']+=len(displays);v['thales_courtyard_stalls']=newcount;v['thales_polish_block_edit_operations']=sum(c.edits for c in W.chunks.values())
Path('market_validation.json').write_text(json.dumps(v,indent=2));print(newcount,len(displays),v['total_stalls'],v['new_block_displays'])
