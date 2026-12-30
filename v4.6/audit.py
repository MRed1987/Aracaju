"""Audit two coherent residential neighborhoods against the exact published Java save.
No residential names or addresses gathered. Locality names are mapped place labels, not boundaries."""
import sys,math,json,zipfile,importlib.util,collections,unicodedata
from pathlib import Path
import numpy as np
from PIL import Image
from shapely import Polygon,Point,box,STRtree,contains_xy
from shapely.ops import unary_union
HERE=Path(__file__).resolve().parent
p=HERE.parent/('v4.5' if (HERE.parent/'v4.5').exists() else 'v45')/'audit.py'
spec=importlib.util.spec_from_file_location('audit45',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Saved,project,sourcegeom,sha,PREFIX,extract,colors=a.Saved,a.project,a.sourcegeom,a.sha,a.PREFIX,a.extract,a.colors
from planner import route_points
BASE_SHA='a87d196bf988c99158a8608296fac16ef2e5a34b396ddd26129846b3aeb1796d'
LOCALITIES={'grageru':'grageru','atalaia':'atalaia','farolandia':'farolandia'}
RES={'house','detached','terrace','semidetached_house','apartments','residential','dormitory'}
SIZE=256
LANDMARKS=[(5741,-2232,100),(6034,-2571,80),(6481,-3365,85),(6824,-3676,95),(2865,1665,110)]
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))
def geom(f,one):
 try:
  p=Polygon([project(one,lat,lon) for lon,lat in f['coords']])
  return p if p.is_valid and not p.is_empty and p.area>1 else None
 except (ValueError,KeyError):return None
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
  k=f['tags'].get('building:use',f['tags'].get('building'))
  if not 28<=g.area<=390:continue
  if k in RES:evidence='explicit_residential'
  elif k=='yes' and g.area<=250:
   if len(landtree.query(g.representative_point(),predicate='within')):evidence='residential_landuse_inference'
   elif len(resroadtree.query(g.representative_point(),predicate='within')):evidence='near_residential_street_inference'
   else:continue
  else:continue
  if k=='apartments':
   try:
    if float(f['tags'].get('building:levels','1').split(';')[0])>5:continue
   except ValueError:continue
  if len(pubtree.query(g,predicate='intersects')):continue
  c=g.representative_point();x,zz=c.coords[0]
  if any((x-X)**2+(zz-Z)**2<(R+20)**2 for X,Z,R in LANDMARKS):continue
  if (math.floor(x/16),math.floor(zz/16)) in locked:continue
  candidates.append((len(polys)-1,c.x,c.y,evidence))
 tree=STRtree(polys);arr=np.array([[x,z] for i,x,z,e in candidates])
 locality={}
 for f in src['points']:
  name=norm(f['tags'].get('name',''))
  if name in LOCALITIES.values():locality[name]=project(one,f['lat'],f['lon'])
 for f in src['features']:
  name=norm(f['tags'].get('name',''))
  if name in LOCALITIES.values() and name not in locality and (g:=geom(f,one)) is not None:locality[name]=g.representative_point().coords[0]
 print('LOCALITY',locality,'candidate',len(candidates),flush=True)
 metadata={};selected_src=[];used=[]
 for key,name in LOCALITIES.items():
  if name not in locality:continue
  cx,cz=locality[name];tiles=[]
  # Select a compact and contiguous high-coverage square within 500m of locality.
  for x0 in range((math.floor(cx/32)-13)*32,(math.floor(cx/32)+9)*32,32):
   for z0 in range((math.floor(cz/32)-13)*32,(math.floor(cz/32)+9)*32,32):
    b=box(x0,z0,x0+SIZE,z0+SIZE);mid=b.centroid
    if math.hypot(mid.x-cx,mid.y-cz)>500 or any(b.intersects(q) for q in used):continue
    ix=np.flatnonzero((arr[:,0]>=x0+9)&(arr[:,0]<x0+SIZE-9)&(arr[:,1]>=z0+9)&(arr[:,1]<z0+SIZE-9))
    if len(ix)<5:continue
    # Prefer most residential geometries, penalize distance gently.
    score=len(ix)-math.hypot(mid.x-cx,mid.y-cz)/65
    tiles.append((score,x0,z0,ix))
  if not tiles:continue
  _,x0,z0,ix=max(tiles,key=lambda v:v[0]);x1,z1=x0+SIZE,z0+SIZE;b=box(x0,z0,x1,z1);used.append(b)
  y0,y1=-1596,-1538;X,Z=np.meshgrid(np.arange(x0,x1)+.5,np.arange(z0,z1)+.5);positions=np.column_stack((X.ravel(),Z.ravel()))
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
   if m.sum()<25 or (m&(lock|publicmask|road|(dt<5.2))).sum()>.10*m.sum():continue
   tags={a:b for a,b in f['tags'].items() if a in ('building','building:use','building:levels','building:material','building:colour','roof:shape','roof:material','roof:colour')}
   rec={'key':int(idx)+1,'osm_way_id':f['id'],'tags':tags,'evidence':evidence,'area_m2':round(g.area,2),'center':[x,zz],'bounds':list(g.bounds),'mask_cells':int(m.sum())}
   records.append(rec);selected_src.append({'osm_way_id':f['id'],'tags':tags,'coords':f['coords'],'neighborhood_sample':key})
  np.savez_compressed(out/(key+'.npz'),v=v,names=np.array(n),owner=ownership,road=road,public=publicmask,lock=lock,traffic=dt,walk=dw)
  (out/(key+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False))
  metadata[key]={'origin':[y0,z0,x0],'bounds':[x0,x1,z0,z1,y0,y1],'locality_point':list(locality[name]),'records':records,'mapped_candidates':len(ix),'entity_count':len(e)}
  top=np.max(np.where(v>0,np.arange(v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0);zz,xx=np.indices(top.shape);palette=np.array([colors(a0) for a0 in n],np.uint8);img=palette[v[np.maximum(top,0),zz,xx]]
  m=np.isin(ownership,[r['key'] for r in records]);img[m]=np.round(.55*img[m]+.45*np.array([249,207,104])).astype(np.uint8)
  Image.fromarray(img).resize((SIZE*3,SIZE*3),Image.Resampling.NEAREST).save(out/(key+'_audit.png'))
  print(key,'tile',x0,z0,'candidates',len(ix),'usable',len(records),'anchors',len(e),flush=True)
 assert len(metadata)>=2 and len(selected_src)>=40
 (out/'audit.json').write_text(json.dumps(metadata,ensure_ascii=False))
 (out/'residential_source.json').write_text(json.dumps({'attribution':'© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright','source':src['provenance'],'features':selected_src,'scope':'selected actual mapped residential footprints near OSM locality points (not official boundaries); no personal addresses or names'},ensure_ascii=False))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
