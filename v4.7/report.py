"""Read-only, aggregate audit. No private names or addresses in output."""
import collections,csv,io,json,sys,zipfile,zlib,struct,math
from pathlib import Path
import numpy as np, nbtlib
from shapely import Polygon,contains_xy
sys.path.insert(0,'v4.6')
from audit import project,PREFIX
from planner import route_points
z=zipfile.ZipFile('base.zip')
out=Path('out')
one=json.loads(z.read(PREFIX+'arnis_one_world.json'))
osm=json.loads(z.read('osm_neighborhoods.json'))['buildings']
res=json.loads(z.read('residential46_validation.json'))
known={h['osm_way_id'] for a in res['areas'].values() for h in a['houses']}
protected={tuple(map(int,l.split())) for l in Path('v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
stats=collections.Counter()
actors=collections.Counter()
entities=collections.Counter()
points=collections.Counter()
for name in z.namelist():
 if not(name.startswith(PREFIX+'entities/') and name.endswith('.mca')):continue
 stats['entity_regions']+=1
 raw=z.read(name)
 for loc in struct.unpack_from('>1024I',raw):
  if not loc:continue
  off=(loc>>8)*4096
  n,t=struct.unpack_from('>IB',raw,off)
  assert t==2
  doc=nbtlib.File.parse(io.BytesIO(zlib.decompress(raw[off+5:off+4+n])))
  stats['entity_chunks']+=1
  for e in doc['Entities']:
   x,y,b=map(float,e['Pos'])
   entities[math.floor(x/16),math.floor(b/16)]+=1
   points[math.floor(x),math.floor(b)]+=1
   actors[str(e['id'])]+=1
print('Entities',actors,flush=True)
traffic,walk=(tree.data for tree in route_points(z))
routes=collections.Counter((math.floor(x/16),math.floor(b/16)) for arr in (traffic,walk) for x,b in arr)
stats.update(traffic_points=len(traffic),walk_points=len(walk),route_chunks=len(routes),entity_total=sum(actors.values()),peak_saved_entities_per_chunk=max(entities.values(),default=0))
flags=['door','bed','glass','ladder','fixture','foliage','light','carpet']
chunks={}
with open(out/'chunks.csv','w') as f:
 w=csv.writer(f);w.writerow(['cx','cz','sections',*flags,'protected24','entities','route_points'])
 for line in open('terrain.txt'):
  x,b,s,*cells=map(int,line.split());key=x,b
  assert key not in chunks
  a=bytearray(256)
  for v in cells:a[v>>8]=v&255
  chunks[key]=bytes(a) if cells else b''
  stats['sections']+=s
  counts=[sum(bool(v&(1<<i)) for v in cells) for i in range(8)]
  for i,c in enumerate(counts):stats[flags[i]+'_chunks']+=int(c>0)
  w.writerow([x,b,s,*counts,int(key in protected),entities[key],routes[key]])
stats['chunks']=len(chunks)
assert len(chunks)==1391718
print('Terrain',stats,flush=True)
empty=bytes(256)
with open(out/'buildings.csv','w') as f:
 w=csv.writer(f);w.writerow(['osm_way','x','z','columns',*flags,'anchors','protected24','route_chunk','entity_chunk','v46','review'])
 for feat in osm:
  stats['source_records']+=1
  if len(feat['coords'])<3:continue
  g=Polygon([project(one,lat,lon) for lon,lat in feat['coords']])
  if not g.is_valid or g.area<1:continue
  a,b,c,d=g.bounds
  if (c-a)*(d-b)>2000000:continue
  x0,z0=math.floor(a),math.floor(b)
  mask=contains_xy(g,np.arange(x0,math.ceil(c))[None,:]+.5,np.arange(z0,math.ceil(d))[:,None]+.5)
  zz,xx=np.nonzero(mask)
  if not len(xx):continue
  xy=list(zip((xx+x0).tolist(),(zz+z0).tolist()))
  keys={(x//16,j//16) for x,j in xy}
  if not keys.issubset(chunks):continue
  bits=np.fromiter(((chunks[x//16,j//16] or empty)[(j%16)*16+x%16] for x,j in xy),np.uint8)
  counts=[np.count_nonzero(bits&(1<<i)) for i in range(8)]
  anchors=sum(points[p] for p in xy)
  lock=[bool(keys&protected),any(p in routes for p in keys),any(p in entities for p in keys),feat['id'] in known]
  use=feat['tags'].get('building:use',feat['tags'].get('building'))
  review=use in ('house','detached','residential','apartments','terrace','semidetached_house') and 40<=len(xy)<=400 and counts[0]>0 and counts[2]>0 and not any(counts[i] for i in (1,4,7)) and not any(lock)
  stats['mapped']+=1;stats['v46_matched']+=int(lock[-1]);stats['review']+=int(review)
  stats['has_anchor']+=int(anchors>0)
  for k,n in zip(flags,counts):stats[k+'_footprints']+=int(n>0)
  w.writerow([feat['id'],round(g.centroid.x),round(g.centroid.y),len(xy),*counts,anchors,*map(int,lock),int(review)])
summary=dict(stats=stats,entities=actors,hotspots=entities.most_common(10))
(out/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary))
