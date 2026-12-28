"""A small synthetic 1.21.4 NBT region tests the independent verifier and guards."""
import sys, tempfile, subprocess, re, pathlib, numpy as np
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
def chunk(cx,cz,existing):
 y=-1580
 d={'DataVersion':T(3,4189),'xPos':T(3,cx),'zPos':T(3,cz),'yPos':T(3,-127),'isLightOn':T(1,1),'sections':T(9,(10,[])),'Heightmaps':T(10,{}),'block_entities':T(9,(10,[]))}
 c=Chunk(encode('',d))
 for x in range(16):
  for z in range(16):
   c.set(x,y-2,z,'stone')
   if 2<=x<=13 and 2<=z<=13:
    c.set(x,y,z,'white_concrete');c.set(x,y+4,z,'red_wool')
    if x in (2,13) or z in (2,13):
     for dy in (1,2,3):c.set(x,y+dy,z,'white_concrete')
 if existing:c.set(3,y+1,3,'bookshelf')
 # two blocks of open doorway, with space to move just inside the room.
 c.set(7,y+1,2,'air');c.set(7,y+2,2,'air')
 top=np.array([c.top(x,z)[0]+2033 for z in range(16) for x in range(16)])
 for k in ('WORLD_SURFACE','MOTION_BLOCKING','OCEAN_FLOOR','MOTION_BLOCKING_NO_LEAVES'):get(c.d,'Heightmaps')[k]=T(12,pack_longs(top,12))
 return c.save()
def run(renew,verify):
 with tempfile.TemporaryDirectory() as tmp:
  p=pathlib.Path(tmp);src=p/'src';out=p/'out';src.mkdir();out.mkdir();prot=p/'protected.txt';prot.write_text('1 0\n')
  path=src/'r.0.0.mca';rewrite_region(path,{0:chunk(0,0,False),1:chunk(1,0,True)},path)
  b=subprocess.check_output([renew,str(src),str(out),str(prot),'1'],text=True);print(b)
  a=subprocess.check_output([verify,str(src),str(out),str(prot),'1'],text=True);print(a)
  stats={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',b.splitlines()[-1])}
  v={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',a.splitlines()[-1])}
  assert stats['scanned']==v['chunks']==2 and v['protected']==1
  assert stats['areas']>=1 and stats['empty_before']>=1 and stats['newly_enhanced']>=1
  for k in ('furniture','accents','lights','windows','roofs','changed_chunks'):assert stats[k]==v[k],(k,stats,v)
  assert stats['furniture']>0 and stats['windows']>0 and stats['roofs']>0
  assert read_region_chunk(src/'r.0.0.mca',1,0)==read_region_chunk(out/'r.0.0.mca',1,0)
  c=Chunk(read_region_chunk(out/'r.0.0.mca',0,0));assert all(c.get(7,y,2)=='air' for y in (-1579,-1578))
  print('PASS: closed room, supported furniture, glazing, same-colour roof, blocked protected chunk, clear doorway, independent complete diff')
if __name__=='__main__':run(sys.argv[1],sys.argv[2])
