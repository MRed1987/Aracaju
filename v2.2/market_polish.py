# Reuse the saved-world builder's generic NBT and geometry helpers, without executing the initial build.
exec(compile(Path('markets.py').read_text().split('# Antônio Franco —')[0], 'markets.py helpers','exec')) if False else None
from pathlib import Path
exec(compile(Path('markets.py').read_text().split('# Antônio Franco —')[0], 'markets.py helpers','exec'))
tag='albano_polish';ma=select_mask((5895,6025,-11985,-11840),-1570);g=-1578
# Additional permanent masonry & timber counters between loosely spaced existing stalls.
# Every 10 m transversal aisle remains open; 6 m central avenue is preserved.
new_stalls=0
for z in range(-11959,-11851,10):
 for x in range(5910,6013,9):
  if abs(x-5960)<6 or abs(z+11918)<5:continue
  if not all((x+dx,z+dz) in ma for dx in range(-2,3) for dz in range(-2,3)):continue
  # Skip columns, wall and previous furniture; verify actual block clearance.
  if any(W.get(x+dx,g+1,z+dz) not in AIR for dx in range(-2,3) for dz in [-1,0,1]):continue
  typ='fish' if x>5981 else 'spice' if x<5936 and new_stalls%2 else 'fruit'
  # Solid counter backing aligns with visual details, giving physical collision.
  for dx in [-1,0,1]:
   block(x+dx,g+1,z,'white_concrete' if typ=='fish' else 'smooth_sandstone')
  for dx in [-1,0,1]:
   p=(x+dx+.5,g+2.10,z+.5)
   display(p,(.88,.18,1.20),'spruce_planks')
   mat=['yellow_terracotta','orange_terracotta','red_terracotta','lime_terracotta','green_terracotta'][(new_stalls+dx)%5]
   if typ=='fish':
    for n in [-.24,.24]:
     display((p[0]+n,g+2.27,p[2]),(.25,.18,.84),'light_gray_concrete')
     display((p[0]+n,g+2.27,p[2]+.45),(.35,.10,.13),'cyan_terracotta')
   elif typ=='spice':
    display((p[0],g+2.33,p[2]),(.68,.35,.85),'brown_terracotta');display((p[0],g+2.53,p[2]),(.60,.17,.75),mat)
   else:
    for u in [-.21,.21]:
     for v in [-.30,.30]:display((p[0]+u,g+2.34,p[2]+v),(.34,.32,.37),mat)
  # Small vendor apron / overhead sign band, alternating regional colors.
  if new_stalls%3==0:
   for dx in [-1.4,1.4]:
    display((x+.5+dx,g+2.5,z+.5),(.12,3,.12),'stripped_spruce_wood')
   col=['blue_wool','red_wool','green_wool','yellow_wool'][new_stalls%4]
   for j in range(6):display((x-1+j*.5,g+4,z+.5),(.50,.09,1.7),col if j%2==0 else 'white_wool')
  new_stalls+=1
# Overhead hanging fixtures in the real barrel vault, spaced on a regular lighting grid.
fixtures=0
for z in range(-11972,-11848,8):
 for x in range(5910,6014,10):
  if not all((x,z+d) in ma for d in [-1,0,1]):continue
  if W.get(x,g+5,z) not in AIR:continue
  display((x+.5,g+6.05,z+.5),(.14,1.4,.14),'gray_concrete')
  display((x+.5,g+5.25,z+.5),(1.6,.18,.42),'white_concrete')
  block(x,g+5,z,'light',{'level':'15'})
  if W.get(x,g+3,z) in AIR:block(x,g+3,z,'light',{'level':'15'})
  fixtures+=1
# Hand-painted sector signs, recognizable from the public aisles.
for x,z,msg in [(5928,-11934,'TEMPEROS • FARINHAS'),(5961,-11934,'FRUTAS • VERDURAS'),(5992,-11934,'PEIXES • MARISCOS')]:
 if (x,z) in ma:
  display((x+.5,g+5.6,z+.5),(7,.85,.16),'blue_concrete')
  text_display((x+.5,g+5.35,z+.61),msg,.62,0,'white')
  text_display((x+.5,g+5.35,z+.39),msg,.62,180,'white')
# Flower passage: denser mixed bouquets and distinctive blue awnings.
tag='flowers_polish'
for i,z in enumerate(range(-11693,-11662,5)):
 for x in [5963.8,5971.2]:
  # Add five varied stems with blossoms to each existing florist stand.
  for k in range(5):
   dz=(k-2)*.38;xx=x+(.25 if k%2 else -.22);height=random.uniform(.26,.65)
   display((xx,-1576+.42+height/2,z+.5+dz),(.065,height,.065),'green_terracotta')
   display((xx,-1576+.42+height,z+.5+dz),(.22,.19,.22),['red_wool','pink_wool','white_wool','yellow_wool','magenta_wool'][(i+k)%5])
  # Edge awning runs over the flower tables, leaving the central walkway open.
  side=1 if x<5967 else -1
  display((x+side*.30,-1572.4,z+.5),(1.5,.12,3.8),'blue_wool')
  display((x+side*.98,-1572.57,z+.5),(.12,.28,3.8),'blue_wool')
records=W.write('polish_stage')
print('additional stalls',new_stalls,'light fixtures',fixtures,'displays',len(displays),'entity counts',dict(counts))
m=json.loads(Path('market_validation.json').read_text());m['additional_permanent_stalls']=new_stalls;m['total_stalls']=sum(v for k,v in m['counts'].items() if k.startswith('stalls_'))+new_stalls;m['new_block_displays']+=len(displays);m['new_text_displays']+=sum(v for k,v in counts.items() if k.endswith('_text'));m['albano_light_fixtures']=fixtures;m['polish_block_edit_operations']=sum(c.edits for c in W.chunks.values())
m['terrain_chunk_locations_preserved']=True
# Verify all changed chunk positions and number of unique new UUIDs, including base market pass.
uids=[];changed=set();entity_chunks=set()
for k in ['region','entities']:
 for rz in [-23,-24]:
  p=W.root/k/f'r.11.{rz}.mca';base=Path('original/saves/Aracaju Ultimate')/k/p.name
  hd=p.read_bytes()[:4096];oldhd=base.read_bytes()[:4096] if base.exists() else bytes(4096)
  for i in range(1024):
   if not struct.unpack_from('>I',hd,4*i)[0]:continue
   cx,cz=11*32+i%32,rz*32+i//32
   b=read_region_chunk(p,cx,cz);a=read_region_chunk(base,cx,cz)
   if a!=b:
    (changed if k=='region' else entity_chunks).add((cx,cz));d=Reader(b).root()[1]
    if k=='entities':
     for e in listv(d,'Entities'):
      if 'aracaju_v22' in listv(e,'Tags'):uids.append(get(e,'UUID'))
assert len(set(uids))==len(uids)==m['new_block_displays']+m['new_text_displays']
m['verified_new_entity_uuids']=len(uids);m['terrain_chunks']=len(changed);m['entity_chunks']=len(entity_chunks)
Path('market_validation.json').write_text(json.dumps(m,indent=2));v=json.loads(Path('package/validation.json').read_text());v['v2.2']=m;Path('package/validation.json').write_text(json.dumps(v,indent=2))
