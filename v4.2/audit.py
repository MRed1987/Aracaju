"""Audit genuine mapped open coastal recreation and pedestrian areas, on v4.1 saved blocks."""
import sys,math,json,zipfile,subprocess,importlib.util
from pathlib import Path
import numpy as np
from PIL import Image
from shapely import Point,box,contains_xy
from shapely.ops import unary_union
HERE=Path(__file__).resolve().parent
p=HERE.parent/('v4.1' if (HERE.parent/'v4.1').exists() else 'v41')/'audit.py'
spec=importlib.util.spec_from_file_location('audit40',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Saved,project,sourcegeom,sha,PREFIX,extract,colors=a.Saved,a.project,a.sourcegeom,a.sha,a.PREFIX,a.extract,a.colors
from planner import route_points
BASE_SHA='3c49397d08878a3200dfc69ca03e9441bebf9011a04f048608bf051597aee4aa'
BBOX='(-10.9830,-37.0450,-10.9720,-37.0340)'
# Distinct coastal stretches; no overlap of audited rectangles.
REGIONS={'crianca':(6528,6704,-3472,-3296),'oceanario':(6704,7008,-3808,-3392),'eventos':(7072,7408,-4256,-3968)}
LANDMARKS=[(5741,-2232,100),(6034,-2571,80),(6481,-3365,85),(2865,1665,110)]
def fetch(out):
 q=f'[out:json][timeout:60];(way["highway"~"^(footway|pedestrian|cycleway|path)$"]{BBOX};way["leisure"~"^(pitch|park|playground|sports_centre|skatepark|recreation_ground)$"]{BBOX};way["place"="square"]{BBOX};way["natural"="water"]{BBOX};way["waterway"]{BBOX};way["building"]{BBOX};nwr["name"~"Oceanário|Oceanario|Tamar|Mundo Maravilhoso|Praça de Eventos",i]{BBOX};way["tourism"="aquarium"]{BBOX};relation["tourism"="aquarium"]{BBOX};);out geom;'
 for url in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'):
  try:
   subprocess.run(['curl','-fLsS','--max-time','90','-A','Aracaju-Minecraft-Orla-Recreation/4.2','-G','--data-urlencode','data='+q,url,'-o',str(out/'raw.json')],check=True)
   d=json.loads((out/'raw.json').read_text());assert not d.get('remark')
   rows=[]
   for i in d['elements']:
    t={k:v for k,v in i.get('tags',{}).items() if k in ('name','highway','place','area','surface','width','access','foot','motor_vehicle','leisure','sport','natural','waterway','lit','bridge','bicycle','footway','building','tourism','amenity','barrier','type')}
    if 'name' in t and not any(x in t['name'].lower() for x in ('oceanário','oceanario','tamar','mundo maravilhoso','praça de eventos')):t.pop('name')
    r={'id':i['id'],'type':i['type'],'tags':t}
    if i['type']=='way':r['coords']=[[x['lon'],x['lat']] for x in i.get('geometry',[])]
    elif i['type']=='node':r.update(lat=i['lat'],lon=i['lon'])
    else:r['members']=[{'role':m.get('role',''),'coords':[[p['lon'],p['lat']] for p in m.get('geometry',[])]} for m in i.get('members',[]) if m.get('type')=='way' and m.get('geometry')]
    rows.append(r)
   assert len(rows)>20 and any(r['id']==390164379 for r in rows) and any(r['id']==529105497 for r in rows)
   return {'source':url,'osm_timestamp':d['osm3s']['timestamp_osm_base'],'bbox':BBOX,'attribution':'© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright','ways':rows}
  except Exception as e:print('Source attempt',url,str(e)[:250],flush=True)
 raise RuntimeError('No verified coastal geometry')
def run(base,out):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 source=fetch(out);(out/'recreation_source.json').write_text(json.dumps(source,ensure_ascii=False))
 z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial');public=json.loads(z.read('osm_public_buildings.json'))
 traffic,walk=route_points(z)
 bld=[g for f in public['buildings'] if (g:=sourcegeom(f,one)) is not None and g.geom_type in ('Polygon','MultiPolygon')]
 roads=[]
 for r in json.loads(z.read('osm_streets.json'))['ways']:
  if r['tags'].get('highway') in ('footway','pedestrian','cycleway','path','steps'):continue
  q=sourcegeom({'type':'way','coords':r['coords']},one)
  if q is not None and q.geom_type=='LineString':roads.append(q.buffer(5.2 if r['tags'].get('highway') in ('primary','secondary','tertiary') else 3.4,cap_style=2))
 locked={tuple(map(int,l.split())) for l in (HERE.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 metadata={}
 features=[(f,g) for f in source['ways'] if (g:=sourcegeom(f,one)) is not None]
 for k,(x0,x1,z0,z1) in REGIONS.items():
  b=box(x0,z0,x1,z1);y0,y1=-1596,-1528
  X,Z=np.meshgrid(np.arange(x0,x1)+.5,np.arange(z0,z1)+.5);positions=np.column_stack((X.ravel(),Z.ravel()))
  def mask(g):return contains_xy(g,X,Z)
  def combined(ls):return mask(unary_union(ls)) if ls else np.zeros(X.shape,bool)
  v,n,e=extract(world,(x0,x1,z0,z1,y0,y1));dt=traffic.query(positions)[0].reshape(X.shape).astype('float32');dw=walk.query(positions)[0].reshape(X.shape).astype('float32')
  path=[];cycle=[];squares=[];recreation=[];water=[];sport=[];fs=[];focus=[];ocean=[];newbld=[];shore=[]
  for f,g in features:
   if not g.intersects(b):continue
   t=f['tags'];h=t.get('highway','');l=t.get('leisure','')
   if t.get('building') and g.geom_type in ('Polygon','MultiPolygon'):newbld.append(g.buffer(2))
   is_ocean=t.get('tourism')=='aquarium' or any(n in t.get('name','').lower() for n in ('oceanário','oceanario','tamar'))
   if is_ocean:
    ocean.append(g);fs.append({'id':f['id'],'tags':t,'geometry':g.__geo_interface__})
   if t.get('access') in ('private','no') or t.get('foot')=='no':continue
   if f['id'] in (390164379,529105497,631942274) and g.geom_type=='Polygon':focus.append(g)
   if t.get('natural')=='water' and g.geom_type=='Polygon':shore.append(g.buffer(18).difference(g.buffer(3.5)))
   if h in ('footway','pedestrian','path','cycleway'):
    if t.get('bridge')=='yes' or t.get('footway')=='crossing':continue
    wid=2.2 if h=='pedestrian' else 1.2
    try:wid=max(.6,min(3.5,float(t['width'])/2))
    except (ValueError,KeyError):pass
    (cycle if h=='cycleway' else path).append(g.buffer(wid,cap_style=2) if g.geom_type=='LineString' else g)
   elif t.get('natural')=='water' or t.get('waterway'):water.append(g.buffer(3) if g.geom_type=='Polygon' else g.buffer(6))
   elif g.geom_type=='Polygon':
    if t.get('place')=='square':squares.append(g)
    elif l=='pitch':sport.append(g); 
    elif l in ('park','playground','skatepark','sports_centre','recreation_ground'):recreation.append(g)
   else:continue
   fs.append({'id':f['id'],'tags':t,'geometry':g.__geo_interface__})
  paths=combined(path);cycles=combined(cycle);plaza=combined(squares);recs=combined(recreation);pitches=combined(sport)
  road=combined([q for q in roads if q.intersects(b)]);building=combined([q.buffer(2) for q in bld if q.intersects(b)]+newbld)
  protected=combined([Point(x,z).buffer(r) for x,z,r in LANDMARKS]);wet=combined(water)
  lock=np.zeros(X.shape,bool)
  for cx,cz in locked:
   xa=max(0,cx*16-x0);xb=min(x1-x0,(cx+1)*16-x0);za=max(0,cz*16-z0);zb=min(z1-z0,(cz+1)*16-z0)
   if xa<xb and za<zb:lock[za:zb,xa:xb]=True
  # Conservative extent of every previous display, including large and translated models.
  for en in e:
   x,Y,z0a=en['pos'];tr=en['transformation'];r=max(5,math.sqrt(sum(float(q)**2 for q in tr.get('scale',[])))+math.sqrt(sum(float(q)**2 for q in tr.get('translation',[])))+6)
   xa=max(0,math.floor(x-r-x0));xb=min(X.shape[1],math.ceil(x+r-x0)+1);za=max(0,math.floor(z0a-r-z0));zb=min(X.shape[0],math.ceil(z0a+r-z0)+1)
   if xa<xb and za<zb:protected[za:zb,xa:xb]|=(X[za:zb,xa:xb]-x)**2+(Z[za:zb,xa:xb]-z0a)**2<=r*r
  ocean_mask=combined([g if g.geom_type in ('Polygon','MultiPolygon') else g.buffer(3) for g in ocean])
  focus_mask=combined(focus)
  shore_mask=combined(shore)&~wet
  allmask=(paths|cycles|plaza|recs|pitches|focus_mask|ocean_mask|shore_mask)
  np.savez_compressed(out/(k+'.npz'),v=v,names=np.array(n),mask=allmask,path=paths,cycle=cycles,plaza=plaza,recreation=recs,pitch=pitches,road=road,building=building,protect=protected,lock=lock,wet=wet,traffic=dt,walk=dw,focus=focus_mask,ocean=ocean_mask,shore=shore_mask)
  (out/(k+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False))
  metadata[k]={'origin':[y0,z0,x0],'bounds':[x0,x1,z0,z1,y0,y1],'features':fs,'entity_count':len(e),'mask_cells':int(allmask.sum())}
  top=np.max(np.where(v>0,np.arange(v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0);zz,xx=np.indices(top.shape);palette=np.array([colors(a0) for a0 in n],np.uint8);img=palette[v[np.maximum(top,0),zz,xx]]
  for m,c in ((paths,[246,218,156]),(cycles,[247,95,90]),(plaza,[245,219,75]),(pitches,[75,220,130]),(protected,[130,70,200]),(focus_mask,[236,148,65]),(ocean_mask,[25,220,220]),(shore_mask,[98,225,172])):
   img[m]=np.round(.55*img[m]+.45*np.array(c)).astype(np.uint8)
  Image.fromarray(img).resize((img.shape[1]*2,img.shape[0]*2),Image.Resampling.NEAREST).save(out/(k+'_audit.png'))
  print('REGION',k,'paths',int(paths.sum()),'cycle',int(cycles.sum()),'plaza',int(plaza.sum()),'recreation',int(recs.sum()),'pitch',int(pitches.sum()),'focus',int(focus_mask.sum()),'ocean',int(ocean_mask.sum()),'shore',int(shore_mask.sum()),'protected',int(protected.sum()),'lock',int(lock.sum()),'entity',len(e),flush=True)
 (out/'audit.json').write_text(json.dumps(metadata,ensure_ascii=False))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
