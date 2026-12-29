"""Audit actual v3.9 blocks and public pedestrian street topology before any edits."""
import sys,math,json,zipfile,subprocess,importlib.util,collections
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from shapely import Point,LineString,box,contains_xy
from shapely.ops import unary_union
HERE=Path(__file__).resolve().parent
p=HERE.parent/('v3.7' if (HERE.parent/'v3.7').exists() else 'v37')/'audit.py'
spec=importlib.util.spec_from_file_location('audit37',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Saved,project,sourcegeom,sha,PREFIX,extract,colors=a.Saved,a.project,a.sourcegeom,a.sha,a.PREFIX,a.extract,a.colors
from planner import route_points
BASE_SHA='837e37720770c91331d7a9ba6ee75a9b5c5f20dd6dba0a33de8c6cf352dc0bfc'
# A walkable spine through the actual commercial pedestrian streets, plus a separate market plaza.
BBOX='(-10.9197,-37.0558,-10.9038,-37.0468)'
def fetch(out):
 q=f'[out:json][timeout:60];(way["highway"="pedestrian"]{BBOX};way["highway"]["name"~"João Pessoa|Laranjeiras|São Cristóvão",i]{BBOX};way["place"="square"]{BBOX};);out geom;'
 for url in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'):
  try:
   subprocess.run(['curl','-fLsS','--max-time','90','-A','Aracaju-Minecraft-Centro/4.0','-G','--data-urlencode','data='+q,url,'-o',str(out/'raw.json')],check=True)
   d=json.loads((out/'raw.json').read_text());assert not d.get('remark')
   rows=[{'id':i['id'],'type':'way','coords':[[x['lon'],x['lat']] for x in i['geometry']],'tags':{k:v for k,v in i.get('tags',{}).items() if k in ('name','highway','place','area','surface','width','access','foot','motor_vehicle')}} for i in d['elements'] if i['type']=='way' and len(i.get('geometry',[]))>1]
   assert len(rows)>5 and any('João Pessoa' in r['tags'].get('name','') and r['tags'].get('highway')=='pedestrian' for r in rows) and any('Laranjeiras' in r['tags'].get('name','') and r['tags'].get('highway')=='pedestrian' for r in rows)
   return {'source':url,'osm_timestamp':d['osm3s']['timestamp_osm_base'],'bbox':BBOX,'attribution':'© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright','ways':rows}
  except Exception as e:print('Source attempt',url,str(e)[:250],flush=True)
 raise RuntimeError('No verified named pedestrian geometry')
def region_mask(geom,x0,x1,z0,z1):
 X,Z=np.meshgrid(np.arange(x0,x1)+.5,np.arange(z0,z1)+.5);return contains_xy(geom,X,Z)
def run(base,out):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 source=fetch(out);(out/'pedestrian_source.json').write_text(json.dumps(source,ensure_ascii=False))
 z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial');public=json.loads(z.read('osm_public_buildings.json'))
 paths=[];squares=[]
 for a0 in source['ways']:
  t=a0['tags'];g=sourcegeom(a0,one)
  if g is None:continue
  if t.get('highway')=='pedestrian' and any(s in t.get('name','') for s in ('João Pessoa','Laranjeiras','São Cristóvão')) and t.get('access') not in ('private','no'):
   paths.append((a0,g))
  elif t.get('place')=='square':squares.append((a0,g))
 assert paths
 traffic,walk=route_points(z)
 bld=[]
 for f in public['buildings']:
  g=sourcegeom(f,one)
  if g is not None and g.geom_type in ('Polygon','MultiPolygon'):bld.append((f,g))
 # Use the municipal square mapped in the already shipped public OSM source.
 market=next((f,sourcegeom(f,one)) for f in public['features'] if f['id']==379449074 and f['type']=='way')
 assert market[1].is_valid
 corridor=unary_union([g.buffer(7,cap_style=2) if g.geom_type=='LineString' else g for f,g in paths])
 # Audited corridor: exclude very distant satellites; retain the named streets' full central extent.
 minx,minz,maxx,maxz=corridor.bounds
 print('PEDESTRIAN',[(f['id'],f['tags'],list(map(round,g.bounds))) for f,g in paths],flush=True)
 print('BOUNDS',corridor.bounds,market[1].bounds,flush=True)
 regions={'calcadao':(corridor,paths),'market':(market[1],[])}
 metadata={}
 for k,(g,ls) in regions.items():
  b=g.buffer(23 if k=='calcadao' else 8);x0,z0,x1,z1=map(int,(math.floor(b.bounds[0]),math.floor(b.bounds[1]),math.ceil(b.bounds[2]),math.ceil(b.bounds[3])))
  assert x1-x0<=850 and z1-z0<=850,(k,b.bounds)
  y0,y1=-1589,-1534
  v,n,e=extract(world,(x0,x1,z0,z1,y0,y1))
  X,Z=np.meshgrid(np.arange(x0,x1)+.5,np.arange(z0,z1)+.5);positions=np.column_stack((X.ravel(),Z.ravel()))
  dt=traffic.query(positions)[0].reshape(X.shape).astype('float32');dw=walk.query(positions)[0].reshape(X.shape).astype('float32')
  # Source road corridors are also excluded independently, including crossings where no vehicle has a route.
  streets=json.loads(z.read('osm_streets.json'))['ways'];roads=[]
  for r in streets:
   rr={'type':'way','coords':r['coords']};q=sourcegeom(rr,one)
   if q is not None and q.geom_type=='LineString' and q.intersects(b):roads.append(q.buffer(4.5 if r['tags'].get('highway') in ('primary','secondary','tertiary') else 3.2,cap_style=2))
  road_mask=region_mask(unary_union(roads),x0,x1,z0,z1) if roads else np.zeros(X.shape,bool)
  # Exclude named public landmark/market footprints and buffer their walls; never rewrite them.
  protect=np.zeros(X.shape,bool);allb=np.zeros(X.shape,bool);buildings=[]
  for f,q in bld:
   if not q.intersects(b):continue
   allb|=region_mask(q.buffer(.35),x0,x1,z0,z1)
   t=f['tags']; typ=t.get('building','')
   if q.distance(g)>8 or q.area<30 or q.area>4000 or typ in ('church','cathedral','chapel','public','government','school','residential','apartments','house','hotel','museum','hospital','yes') and not t.get('shop'):continue
   if 'mercado' in t.get('name','').lower() or t.get('amenity') in ('marketplace','place_of_worship','school','hospital','townhall'):continue
   buildings.append({'id':f['id'],'type':f['type'],'tags':{j:t[j] for j in ('building','shop','amenity','name') if j in t},'geometry':q.__geo_interface__})
  # Also include already mapped public retail POIs that lie in exactly one nearby generic building.
  for f in public['features']:
   t=f['tags']
   if not (t.get('shop') or t.get('amenity') in ('restaurant','cafe','fast_food','pharmacy')):continue
   q=sourcegeom(f,one)
   if q is None or q.distance(g)>16:continue
   c=[(a0,p) for a0,p in bld if 30<=p.area<=1800 and p.covers(q.representative_point()) and p.distance(g)<=8 and a0['tags'].get('building') not in ('church','cathedral','chapel','public','government','school','residential','apartments','house','hotel','museum','hospital')]
   if len(c)!=1:continue
   a0,p=c[0]
   if any(r['id']==a0['id'] for r in buildings):continue
   buildings.append({'id':a0['id'],'type':a0['type'],'tags':{j:t[j] for j in ('shop','amenity','name') if j in t},'geometry':p.__geo_interface__,'poi':f['id']})
  for f,q in bld:
   if q.intersects(b) and (f['id']==193467602 or f['tags'].get('amenity')=='marketplace' or f['tags'].get('building') in ('church','cathedral','chapel','public','government','school','museum') or 'mercado' in f['tags'].get('name','').lower()):
    protect|=region_mask(q.buffer(3),x0,x1,z0,z1)
  # Preserve earlier private / bespoke landmarks protected by exact chunk manifest, particularly Antônio Franco.
  locked={tuple(map(int,l.split())) for l in (HERE.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
  lockedmask=np.zeros(X.shape,bool)
  for cx,cz in locked:
   xa=max(0,cx*16-x0);xb=min(x1-x0,(cx+1)*16-x0);za=max(0,cz*16-z0);zb=min(z1-z0,(cz+1)*16-z0)
   if xa<xb and za<zb:lockedmask[za:zb,xa:xb]=True
  mask=region_mask(g,x0,x1,z0,z1)
  np.savez_compressed(out/(k+'.npz'),v=v,names=np.array(n),mask=mask,road=road_mask,building=allb,protect=protect|lockedmask,traffic=dt,walk=dw)
  (out/(k+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False))
  # Source building polygons and mapped street polylines, no private residences.
  metadata[k]={'origin':[y0,z0,x0],'bounds':[x0,x1,z0,z1,y0,y1],'geometry':g.__geo_interface__,'streets':[{'id':f['id'],'tags':f['tags'],'geometry':q.__geo_interface__} for f,q in ls],'buildings':buildings,'entity_count':len(e),'mask_cells':int(mask.sum())}
  top=np.max(np.where(v>0,np.arange(v.shape[0])[:,None,None],-1),axis=0);zz,xx=np.indices(top.shape);palette=np.array([colors(a0) for a0 in n],np.uint8);img=palette[v[np.maximum(top,0),zz,xx]]
  img[mask]=np.round(.55*img[mask]+.45*np.array([220,200,94])).astype(np.uint8)
  for r in e:
   x,Y,z0a=r['pos'];u=math.floor(x)-x0;w=math.floor(z0a)-z0
   if 0<=u<img.shape[1] and 0<=w<img.shape[0]:img[w,u]=[231,75,60]
  Image.fromarray(img).resize((img.shape[1]*2,img.shape[0]*2),Image.Resampling.NEAREST).save(out/(k+'_audit.png'))
  print('REGION',k,'bounds',metadata[k]['bounds'],'public retail',len(buildings),'entities',len(e),'pedestrian cells',mask.sum(),flush=True)
 (out/'audit.json').write_text(json.dumps(metadata,ensure_ascii=False))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
