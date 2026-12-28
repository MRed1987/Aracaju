from nbt import *
W=World('package/saves/Aracaju Ultimate');old=World('original/saves/Aracaju Ultimate')
count=0;edits=collections.Counter()
# A few connections from public paths to the courtyard and halls, verified by probing columns.
for z in [-11660,-11659,-11658,-11657,-11656]:
 for x in range(5964,5971):
  for y in range(-1576,-1572):
   W.set(x,y,z,'air')
for z in range(-11699,-11695):
 for x in range(5965,5970):
  for y in range(-1577,-1573):W.set(x,y,z,'air')
# Ensure the hall ends are accessible in the open-paved entrance sections.
for x in range(5956,5964):
 for z in range(-11979,-11975):
  for y in range(-1577,-1573):W.set(x,y,z,'air')
# Save deliberate openings; later recompute all original and revised column heights.
open_records=W.write('repair_stage')
# Compare all original streams; recompute 12-bit heightmaps across each changed chunk.
for rx,rz in [(11,-23),(11,-24)]:
 up={};path=W.root/'region'/f'r.{rx}.{rz}.mca';base=old.root/'region'/path.name
 old_header=base.read_bytes()[:4096];new_header=path.read_bytes()[:4096]
 assert all(bool(struct.unpack_from('>I',old_header,4*i)[0])==bool(struct.unpack_from('>I',new_header,4*i)[0]) for i in range(1024))
 for i in range(1024):
  if not struct.unpack_from('>I',old_header,4*i)[0]:continue
  cx,cz=rx*32+i%32,rz*32+i//32
  a=read_region_chunk(base,cx,cz);b=read_region_chunk(path,cx,cz)
  if a==b:continue
  C=Chunk(b);orig=Chunk(a);hs=get(C.d,'Heightmaps')
  for k,(t,raw) in hs.items():
   a=unpack_longs(get(get(orig.d,'Heightmaps'),k),12,256)
   ignore=set()
   if k=='OCEAN_FLOOR':ignore={'water','lava','kelp','kelp_plant','seagrass','tall_seagrass'}
   elif k=='MOTION_BLOCKING_NO_LEAVES':ignore={n for sec in C.sections.values() for n in sec.names if n.endswith('_leaves')}
   for z in range(16):
    for x in range(16):
     # Preserve old heightmap entries for unchanged columns. For changed ones,
     # update only if their highest block or physical top changed.
     prev=orig.top(x,z,ignore);now=C.top(x,z,ignore)
     if prev!=now:a[z*16+x]=max(0,now[0]+2033)
   hs[k]=T(12,pack_longs(a,12))
  new=encode(C.name,C.d);Reader(new).root();up[i]=new;count+=1
 q=Path('repair_stage')/'region'/path.name;rewrite_region(path,up,q)
 for i,b in up.items():assert read_region_chunk(q,rx*32+i%32,rz*32+i//32)==b
 os.replace(q,path)
print('Corrected 12-bit heightmaps for',count,'changed chunks; original chunk locations retained')
