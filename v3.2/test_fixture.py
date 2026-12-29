import sys,tempfile,subprocess,re,pathlib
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

from models import build_models
def run(exe):
 geo=build_models();assert len(geo)==33 and sum(len(g['parts']) for g in geo.values())==1093
 with tempfile.TemporaryDirectory() as tmp:
  p=pathlib.Path(tmp);src=p/'src';masks=p/'masks';out=p/'out';src.mkdir();masks.mkdir();out.mkdir();prot=p/'protected.txt';prot.write_text('1 0\n')
  f=src/'r.0.0.mca';rewrite_region(f,{0:chunk(0,0,False),1:chunk(1,0,True)},f)
  (masks/'r.0.0.tsv').write_text(''.join(f'{z} 2 13 1 1 -1580 0\n{z} 18 29 2 5 -1580 0\n' for z in range(2,14)))
  before=f.read_bytes();s=subprocess.check_output([exe,str(src),str(masks),str(out),str(prot)],text=True);print(s)
  assert f.read_bytes()==before
  rows=[r.split() for r in (out/'placements.tsv').read_text().splitlines()];assert rows
  for r in rows:
   x,y,z,d,span,bid,kind,area,vx,vz=map(int,r[:10]);assert 3<=x<=12 and 3<=z<=12 and bid==1 and kind==1 and geo[r[10]]['span']==span and (x,z)!=(7,3)
 print('PASS: original models, protected chunk, real room, reserved placement, no terrain changes')
if __name__=='__main__':run(sys.argv[1])
