import sys,csv,nbtlib,io,zlib,struct
sys.path.insert(0,'v4.6')
from audit import *
BASE_SHA='60577dac41de8ee5ce41fc5f577e0f6eb181469a0cdbbcaf9cca5bc382d44863'
SIZE=80
def rows(name):
 return list(csv.DictReader(open('v4.7/results/'+name+'.csv')))
def dense(z,out):
 groups=collections.defaultdict(list);result=[]
 for r in rows('dense'):
  x,b=int(r['cx']),int(r['cz']);groups[x//32,b//32].append((x,b,int(r['entities'])))
 for (rx,rz),ls in groups.items():
  raw=z.read(PREFIX+f'entities/r.{rx}.{rz}.mca')
  for x,b,n in ls:
   off=(struct.unpack_from('>I',raw,4*((b%32)*32+x%32))[0]>>8)*4096
   size,t=struct.unpack_from('>IB',raw,off);assert t==2
   es=nbtlib.File.parse(io.BytesIO(zlib.decompress(raw[off+5:off+4+size])))['Entities']
   kinds=collections.Counter();materials=collections.Counter();tags=collections.Counter()
   for e in es:
    kinds[str(e['id'])]+=1
    materials[str(e.get('block_state',{}).get('Name',e.get('item',{}).get('id','other')))]+=1
    tags.update(str(a) for a in e.get('Tags',[]) if str(a).isascii() and len(str(a))<50)
   result.append(dict(chunk=[x,b],positions=n,stored=len(es),types=kinds,materials=materials.most_common(5),tags=tags.most_common(4)))
 assert len(result)==63
 (out/'density.json').write_text(json.dumps(sorted(result,key=lambda r:-r['positions'])))
def run(base,out):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial')
 src=json.loads(z.read('osm_neighborhoods.json'));public=json.loads(z.read('osm_public_buildings.json'))
 locked={tuple(map(int,l.split())) for l in (HERE.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 roads=[];resroads=[];traffic,walk=route_points(z)
 from shapely import LineString
 for f in json.loads(z.read('osm_streets.json'))['ways']:
  t=f['tags'];h=t.get('highway','')
  if h in ('footway','pedestrian','cycleway','path','steps'):w=1.5
  else:w=5.2 if h in ('primary','secondary','tertiary','trunk') else 3.2
  if len(f['coords'])<2:continue
  q=LineString([project(one,lat,lon) for lon,lat in f['coords']])
  if q.length>0:
   roads.append(q.buffer(w,cap_style=2))
   if h in ('residential','living_street'):resroads.append(q.buffer(55,cap_style=2))
 roadtree=STRtree(roads);resroadtree=STRtree(resroads)
 land=[g for f in src['features'] if f['tags'].get('landuse')=='residential' and (g:=geom(f,one)) is not None];landtree=STRtree(land)
 pub=[g for f in public['buildings'] if any(x in f['tags'] for x in ('amenity','tourism','shop','leisure','name')) and (g:=sourcegeom(f,one)) is not None and g.geom_type in ('Polygon','MultiPolygon')]
 pubtree=STRtree(pub)
 polys=[];features=[];candidates=[]
 for f in src['buildings']:
  g=geom(f,one)
  if g is None:continue
  polys.append(g);features.append(f)

  if f['id'] in targets:candidates.append((len(polys)-1,g.centroid.x,g.centroid.y,'explicit_residential'))
 tree=STRtree(polys)
 dense(z,out)
 metadata={};selected_src=[]
 assert len(candidates)==18
 for j,(idx,x,zz,evidence) in enumerate(candidates):
  key=str(features[idx]['id']);ix=[j];x0=int(x)-40;z0=int(zz)-40;x1=x0+SIZE;z1=z0+SIZE;b=box(x0,z0,x1,z1)
  y0,y1=-1608,-1500;X,Z=np.meshgrid(np.arange(x0,x1)+.5,np.arange(z0,z1)+.5);positions=np.column_stack((X.ravel(),Z.ravel()))
  def mask(g):return contains_xy(g,X,Z)
  def combined(ls):return mask(unary_union(ls)) if ls else np.zeros(X.shape,bool)
  v,n,e=extract(world,(x0,x1,z0,z1,y0,y1))
  dt=traffic.query(positions)[0].reshape(X.shape).astype('float32');dw=walk.query(positions)[0].reshape(X.shape).astype('float32')
  ownership=np.zeros(X.shape,np.int32);index={}
  for idx in tree.query(b,predicate='intersects'):
   g=polys[int(idx)];m=mask(g);ownership[m& (ownership!=0)]=-1;ownership[m&(ownership==0)]=int(idx)+1
  publicmask=combined([pub[int(i)].buffer(1.0) for i in pubtree.query(b,predicate='intersects')])
  road=combined([roads[int(i)] for i in roadtree.query(b,predicate='intersects')])
  lock=np.zeros(X.shape,bool)
  for lx,lz in locked:
   xa=max(0,lx*16-x0);xb=min(SIZE,(lx+1)*16-x0);za=max(0,lz*16-z0);zb=min(SIZE,(lz+1)*16-z0)
   if xa<xb and za<zb:lock[za:zb,xa:xb]=True
  records=[]
  for j in ix:
   idx,x,zz,evidence=candidates[int(j)];g=polys[idx];f=features[idx]
   if not b.buffer(-4).covers(g):continue
   m=ownership==idx+1
   assert m.sum()>=20
   tags={a:b for a,b in f['tags'].items() if a in ('building','building:use','building:levels','building:material','building:colour','roof:shape','roof:material','roof:colour')}
   rec={'key':int(idx)+1,'osm_way_id':f['id'],'tags':tags,'evidence':evidence,'area_m2':round(g.area,2),'center':[x,zz],'bounds':list(g.bounds),'mask_cells':int(m.sum())}
   records.append(rec);selected_src.append({'osm_way_id':f['id'],'tags':tags,'coords':f['coords'],'neighborhood_sample':key})
  lights=[]
  for iz,ix0 in zip(*np.where(m)):
   X0,Z0=x0+int(ix0),z0+int(iz)
   for Y in range(y0,y1):
    if world.get(X0,Y,Z0)=='light':lights.append([X0,Y,Z0])
  np.savez_compressed(out/(key+'.npz'),v=v,names=np.array(n),owner=ownership,road=road,public=publicmask,lock=lock,traffic=dt,walk=dw)
  (out/(key+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False))
  metadata[key]={'lights':lights,'origin':[y0,z0,x0],'bounds':[x0,x1,z0,z1,y0,y1],'locality_point':[x,zz],'records':records,'mapped_candidates':len(ix),'entity_count':len(e)}
 (out/'audit.json').write_text(json.dumps(metadata,ensure_ascii=False))
 (out/'residential_source.json').write_text(json.dumps({'attribution':'© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright','source':src['provenance'],'features':selected_src,'scope':'selected actual mapped residential footprints from v4.7 review; no personal addresses or names'},ensure_ascii=False))
targets={int(r['osm_way']) for r in rows('review')}
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

