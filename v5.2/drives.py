from survey52 import streets,BASE
from pathlib import Path
import numpy as np,sys,json,zipfile
from shapely import LineString,STRtree,box,contains_xy
def run(base,out):
 assert streets.sha(base)==BASE
 zfile=zipfile.ZipFile(base);one=json.loads(zfile.read(streets.PREFIX+'arnis_one_world.json'))
 blocked={tuple(map(int,l.split())) for l in Path('v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 traffic,walk=streets.route_points(zfile)
 roads=[];targets=[]
 ways={f['id']:f for f in json.loads(zfile.read('osm_streets.json'))['ways']}
 ways.update({f['id']:f for f in json.loads(zfile.read('osm_neighborhoods.json'))['features'] if f['tags'].get('service')=='driveway'})
 for f in ways.values():
  t=f['tags']
  if not (t.get('highway') or t.get('service')=='driveway') or len(f.get('coords',[]))<2:continue
  line=LineString([streets.project(one,lat,lon) for lon,lat in f['coords']])
  if line.length<1:continue
  drive=t.get('service')=='driveway'
  if drive and 10<=line.length<=50 and not t.get('tunnel') and not t.get('bridge'):
   targets.append((f['id'],line))
  roads.append((f['id'],line.buffer(2 if drive or t.get('highway') in ('steps','cycleway','footway','path') else 5)))
 assert len(targets)>0
 tree=STRtree([p for _,p in roads]);out.mkdir(exist_ok=True)
 metadata={}
 for ident,line in targets:
  x,z=line.interpolate(.5,normalized=True).coords[0]
  x=int(x)-40;z=int(z)-40
  if (int((x+40)//16),int((z+40)//16)) in blocked:continue
  bounds=[x,x+80,z,z+80,-1600,-1510];world=streets.Saved(zfile,out/'partial')
  v,n,e=streets.extract(world,bounds)
  X,Z=np.meshgrid(np.arange(x,x+80)+.5,np.arange(z,z+80)+.5)
  lock=np.zeros(X.shape,bool)
  for i in tree.query(box(x,z,x+80,z+80)):
   if roads[i][0]!=ident:lock|=contains_xy(roads[i][1],X,Z)
  for a in e:
   u,y,w=a['pos'];lock|=(X-u)**2+(Z-w)**2<12**2
  for i in range(80):
   for j in range(80):
    if ((x+i)//16,(z+j)//16) in blocked:lock[j,i]=True
  pts=np.column_stack((X.ravel(),Z.ravel()))
  for route,dist in [(traffic,7),(walk,4)]:lock|=route.query(pts)[0].reshape(X.shape)<dist
  key='d'+str(ident)
  np.savez_compressed(out/(key+'.npz'),v=v,names=np.array(n),lock=lock,road=lock,dist=np.zeros_like(X))
  metadata[key]=dict(bounds=bounds,way=ident,entities=len(e),line=list(line.coords),street='Acesso '+str(ident))
 print(len(targets),len(metadata))
 (out/'drives.json').write_text(json.dumps(metadata))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
