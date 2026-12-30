"""Extract the 100 priority squares with a 32-block inspection margin."""
import sys,csv,zipfile,json
from pathlib import Path
import numpy as np
sys.path.insert(0,'v4.6')
from audit import Saved,extract,sha,PREFIX,project,sourcegeom,geom,route_points,STRtree,box,contains_xy
BASE='4d5ee8420a5ca36ae31692f7b3ae7fcb37046b897a0e139a98319551235fe80a'
def run(base,out):
 assert sha(base)==BASE
 z=zipfile.ZipFile(base);out.mkdir(exist_ok=True)
 one=json.loads(z.read(PREFIX+'arnis_one_world.json'))
 blocked={tuple(map(int,l.split())) for l in Path('v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 polys=[]
 for f in json.loads(z.read('osm_neighborhoods.json'))['buildings']:
  g=geom(f,one)
  if g is not None:polys.append(g)
 for f in json.loads(z.read('osm_public_buildings.json'))['buildings']:
  g=sourcegeom(f,one)
  if g is not None and g.is_valid and g.area>0:polys.append(g)
 tree=STRtree(polys);traffic,walk=route_points(z)
 metadata={}
 for j,row in enumerate(csv.DictReader(open('v4.8/supplement.csv')),1):
  x=int(row['x_min'])-32;b=int(row['z_min'])-32
  bounds=[x,x+192,b,b+192,-1600,-1510]
  world=Saved(z,out/'partial')
  v,n,e=extract(world,bounds)
  X,Z=np.meshgrid(np.arange(x,x+192)+.5,np.arange(b,b+192)+.5)
  lock=np.zeros(X.shape,bool)
  for i in tree.query(box(x,b,x+192,b+192)):
   lock|=contains_xy(polys[int(i)].buffer(2),X,Z)
  for u in range(0,192,16):
   for w in range(0,192,16):
    if ((x+u)//16,(b+w)//16) in blocked:lock[w:w+16,u:u+16]=True
  for a in e:
   u,y,w=a['pos'];lock|=(X-u)**2+(Z-w)**2<12**2
  pts=np.column_stack((X.ravel(),Z.ravel()))
  for route,dist in [(traffic,7),(walk,3)]:
   lock|=route.query(pts)[0].reshape(X.shape)<dist
  key=str(j)
  np.savez_compressed(out/(key+'.npz'),v=v,names=np.array(n),lock=lock)
  metadata[key]=dict(bounds=bounds,entities=len(e))
  print(j,x,b,len(e),round(lock.mean(),2),flush=True)
 assert len(metadata)==100
 (out/'audit.json').write_text(json.dumps(metadata))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
