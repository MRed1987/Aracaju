"""Extract the residential street samples with a 32-block inspection margin."""
import sys,csv,zipfile,json
from pathlib import Path
import numpy as np
sys.path.insert(0,'v4.6')
from audit import Saved,extract,sha,PREFIX,project,sourcegeom,geom,route_points,STRtree,box,contains_xy
BASE='6bd2b2c996296af3373c5e2b91a1a70b30ed71c78faf430059b2e3ef71cd4236'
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

 from shapely import LineString,points,distance
 import math
 roads=[];targets=[]
 for f in json.loads(z.read('osm_streets.json'))['ways']:
  t=f['tags'];h=t.get('highway','')
  if not h or len(f['coords'])<2:continue
  line=LineString([project(one,lat,lon) for lon,lat in f['coords']])
  if line.length<1:continue
  roads.append(line.buffer(2 if h in ('path','footway','cycleway','steps','pedestrian') else 8 if h in ('primary','secondary','trunk','motorway','tertiary') else 5))
  if h=='residential' and line.length>140 and t.get('name'):
   pt=line.interpolate(.5,normalized=True)
   if (math.floor(pt.x/16),math.floor(pt.y/16)) not in blocked:
    targets.append((f['id'],t['name'],pt,line))
 roadtree=STRtree(roads)
 metadata={};used=[];names=set()
 for way,name,pt,line in sorted(targets,key=lambda t:(t[0]*2654435761)%4294967296):
  if name in names or any(abs(pt.x-u)<210 and abs(pt.y-w)<210 for u,w in used):continue
  x=int(pt.x//16)*16-96;b=int(pt.y//16)*16-96
  j=len(metadata)+1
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

  road=np.zeros(X.shape,bool)
  for i in roadtree.query(box(x,b,x+192,b+192)):
   road|=contains_xy(roads[int(i)],X,Z)
  dist=distance(points(X,Z),line).astype('float32')
  if not any(n0.endswith('_door') for n0 in n):continue
  key=str(j);names.add(name);used.append((pt.x,pt.y))
  np.savez_compressed(out/(key+'.npz'),v=v,names=np.array(n),lock=lock,road=road,dist=dist)
  metadata[key]=dict(bounds=bounds,entities=len(e),street=name,way=way)
  print(j,name,flush=True)
  if j==50:break
 assert len(metadata)>=10
 (out/'audit.json').write_text(json.dumps(metadata,ensure_ascii=False))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
