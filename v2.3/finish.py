from nbt import *
import json, csv, gzip, zipfile, math, collections, hashlib
P=Path('package');W=World(P/'saves/Aracaju Ultimate');V=json.loads(Path('antonio_validation.json').read_text())
# Compare actual on-disk changed chunks to original, including unaffected columns.
B=zipfile.ZipFile('base.zip');base=Path('original');base.mkdir(exist_ok=True)
for kind in ['region','entities']:
 p='saves/Aracaju Ultimate/'+kind+'/r.11.-23.mca'
 q=base/kind/'r.11.-23.mca';q.parent.mkdir(exist_ok=True);q.write_bytes(B.read(p))
changed=collections.Counter(); uuids=[]; removed=0; other_entities=[]; stale=[]
for kind in ['region','entities']:
 old=base/kind/'r.11.-23.mca';new=W.root/kind/old.name
 for k in range(1024):
  cx,cz=11*32+k%32,-23*32+k//32
  a=read_region_chunk(old,cx,cz);b=read_region_chunk(new,cx,cz)
  assert (a is None)==(b is None) or kind=='entities'
  if a==b:continue
  changed[kind]+=1
  if kind=='entities':
   A=listv(Reader(a).root()[1],'Entities') if a else [];C=listv(Reader(b).root()[1],'Entities')
   def isold(e):return 'antonio_franco' in listv(e,'Tags') and 'aracaju_v22' in listv(e,'Tags')
   def isnew(e):return 'antonio_franco' in listv(e,'Tags') and 'aracaju_v23' in listv(e,'Tags')
   assert [e for e in A if not isold(e)]==[e for e in C if not isnew(e)]
   removed+=sum(isold(e) for e in A)
   uuids.extend(get(e,'UUID') for e in C if isnew(e))
  else:
   A=Chunk(a);C=Chunk(b)
   for xx in range(16):
    x=cx*16+xx
    for zz in range(16):
     z=cz*16+zz
     if 5940<=x<=5993 and -11658<=z<=-11606:continue
     for sy in A.sections.keys()|C.sections.keys():
      for y in range(sy*16,sy*16+16):assert A.get(x,y,z)==C.get(x,y,z)
   for key,(t,raw) in get(C.d,'Heightmaps',{}).items():
    assert len(raw)==416
    heights=unpack_longs(raw,12,256)
    for x in range(16):
     for z in range(16):
      if not(5940<=cx*16+x<=5993 and -11658<=cz*16+z<=-11606):continue
      # verify exact WORLD_SURFACE top; original convention ignores invisible light
      if key=='WORLD_SURFACE':
       assert heights[z*16+x]==C.top(x,z)[0]+2033,(cx,cz,x,z,key,heights[z*16+x],C.top(x,z))
   for e in listv(C.d,'block_entities'):
    x,y,z=get(e,'x'),get(e,'y'),get(e,'z')
    if x is not None and 5940<=x<=5993 and -11658<=z<=-11606 and -1576<=y<=-1543:stale.append((x,y,z,get(e,'id')))
assert len(uuids)==len(set(uuids))==V['new_block_displays']+V['new_text_displays']
assert removed==V['retired_v22_market_entities']==976
assert not stale,stale
V.update({'verified_entity_uuids':len(uuids),'verified_exact_unchanged_columns_outside_footprint':True,'verified_original_region_chunk_positions':True,'verified_heightmap_bits':12,'verified_preserved_nonmarket_entities':True,'base_sha256':'ca2f98ce74d67fdf5f9456051453e75a2093206464aaee246752d3c5ad7940c2'})
# Update title, keep all previous datapacks and other world properties.
d=W.root/'level.dat';n,a=Reader(gzip.decompress(d.read_bytes())).root();level=get(a,'Data');level['LevelName']=T(8,'Aracaju 1:1 — Ultimate Antônio Franco Edition');d.write_bytes(gzip.compress(encode(n,a)))
# Add four tours, preserve existing 27. Courtyard destination gets new walkable arrival.
D=W.root/'datapacks/aracaju_explorer/data/aracaju/function'
menu=D/'tour.mcfunction';items=json.loads(menu.read_text().strip()[len('tellraw @s '):])
tours={'antonio_franco':('Mercado Antônio Franco — pátio',0,-32),'antonio_entrada':('Mercado Antônio Franco — entrada',-90,-10),'antonio_artesanato':('Mercado Antônio Franco — artesanato',-90,0),'antonio_cacarola':('Mercado Antônio Franco — Caçarola',-90,0),'antonio_panorama':('Mercado Antônio Franco — panorama',135,28)}
land=P/'Landmarks.csv';rows=list(csv.reader(land.open()));rows=[r for r in rows if len(r)<2 or r[1] not in tours]
for k,(label,yaw,pitch) in tours.items():
 x,y,z=V['verified_arrivals'][k];cmd=f'tp @s {x+.5:g} {y} {z+.5:g} {yaw} {pitch}'
 (D/'tour'/f'{k}.mcfunction').write_text('# Block clearance verified in saved world.\n'+cmd+'\ntellraw @s '+json.dumps({'text':label,'color':'aqua'},ensure_ascii=False)+'\n')
 if k!='antonio_franco':
  items.insert(-3,{'text':label+'\n','color':'aqua','underlined':True,'clickEvent':{'action':'run_command','value':'/function aracaju:tour/'+k},'hoverEvent':{'action':'show_text','contents':{'text':label}}})
 rows.append([label,k,5967,-11632,x+.5,y,z+.5])
menu.write_text('tellraw @s '+json.dumps(items,ensure_ascii=False)+'\n')
with land.open('w') as f:csv.writer(f).writerows(rows)
V['tour_destinations']=31
Path('antonio_validation.json').write_text(json.dumps(V,indent=2));(P/'antonio_validation.json').write_text(json.dumps(V,indent=2))
for name in ['README_EN.txt','LAES-MIG.txt']:
 f=P/name;old=f.read_text()
 if name=='LAES-MIG.txt':
  intro=f"""ARACAJU 1:1 — ULTIMATE ANTÔNIO FRANCO EDITION v2.3.0
Komplet Minecraft Java Edition 1.21.4-verden. Udpak, flyt saves/Aracaju Ultimate til Minecrafts saves-mappe. Behold arnis_tall-datapakken. Alle tidligere bydele er bevaret.
NYT I V2.3: Mercado Municipal Antônio Franco ombygget på sin 54 × 53 m kortbaserede grundplan. Glat tilspidset rustrødt klokketårn, 4 urskiver, gule historiske facader, buegange, rød sokkel, ornamenteret balustrade, stribede metalpladetage, åbent gårdrum, terrasse og Caçarola-inspireret spisested. 32 individuelt modellerede boder med keramik, flettede kurve, tekstiler, hængekøjer og krydderier. {V['new_block_displays']:,} nye block displays og {V['new_text_displays']} tekstdisplays. /function aracaju:tour giver 31 destinationer.
Afgrænsede ændringer: 16 terrænchunks, 16 entity-chunks; alle øvrige regionfiler og bydele bevaret. Ikke opmålt fotogrammetri; butikslayout, skiltning, møbler og visse arkitekturdetaljer er fortolket. Offline-renderinger er af gemt voxelgeometri, ikke spilskærmbilleder. Spilklienten er ikke testet; den tætte geometri kan påvirke FPS.

"""
 else:
  intro=f"""ARACAJU 1:1 — ULTIMATE ANTÔNIO FRANCO EDITION v2.3.0
Complete Minecraft Java Edition 1.21.4 standalone save. Keep bundled arnis_tall datapack.
New: Mercado Municipal Antônio Franco, reconstructed on its mapped 54 × 53 m footprint with tapered ochre-rust clock tower, four clock faces, historical ochre façades, red plinths, archways, decorative balustrades, striped sheet-metal roof, open courtyard, artisan stalls and Caçarola-inspired terrace. 32 distinct stalls, {V['new_block_displays']:,} block displays, {V['new_text_displays']} text displays. /function aracaju:tour opens 31 destinations. All previous areas retained.
Architectural dimensions and interior layout are photographic interpretations, not a survey; offline renders are actual saved geometry, not client screenshots. Client not tested; dense displays can reduce FPS. See antonio_validation.json.

"""
 f.write_text(intro+old)
print('Verified',changed,len(uuids),'new UUIDs,',removed,'retired, all nonmarket columns and other entities unchanged')
