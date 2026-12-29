"""Conservative source-use match against actual saved building roofs and ground."""
from pathlib import Path
import zipfile,shutil,struct,re,hashlib,sys,json,math,collections,csv
import numpy as np
from shapely import Polygon,Point,contains_xy,STRtree
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
BASE_SHA='67bf63f2810a70be3fda50e0965f57049acda9a9730a992916aee4c27edd36b9'
PREFIX='saves/Aracaju Ultimate/'
TYPES=['unknown','residential','hotel','restaurant','retail','food_shop','clothing','office','education','healthcare','religious','sports','industrial','civic','library']
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def project(one,lat,lon):
 r=6371000*math.cos(math.radians(one['origin_lat']))*one['scale'];m=lambda a:math.log(math.tan(math.pi/4+math.radians(a)/2))
 return r*math.radians(lon-one['origin_lon']),-r*(m(lat)-m(one['origin_lat']))
def use(t,building=True):
 a=t.get('amenity','');s=t.get('shop','');tour=t.get('tourism','');leisure=t.get('leisure','');b=t.get('building:use',t.get('building','')) if building else ''
 if a in ('restaurant','cafe','fast_food','bar','pub','food_court','ice_cream') or b=='restaurant':return 'restaurant'
 if a in ('marketplace',) or s in ('supermarket','convenience','bakery','butcher','greengrocer','seafood','deli','food','beverages','general','cheese','pastry','farm'):return 'food_shop'
 if s in ('clothes','shoes','fashion','boutique','tailor','fabric','bag'):return 'clothing'
 if a in ('pharmacy','hospital','clinic','doctors','dentist','veterinary') or t.get('healthcare') not in ('',None,'no') or b in ('hospital','clinic'):return 'healthcare'
 if s not in ('',None,'no','vacant','closed','yes'):return 'retail'
 if a in ('school','kindergarten','university','college','language_school','music_school','driving_school','training') or b in ('school','kindergarten','university','college'):return 'education'
 if a=='library' or b=='library':return 'library'
 if a=='place_of_worship' or b in ('church','temple','chapel','cathedral','mosque','synagogue'):return 'religious'
 if leisure in ('fitness_centre','sports_centre','sports_hall','stadium','fitness_station') or b in ('sports_hall','stadium'):return 'sports'
 if tour in ('hotel','guest_house','hostel','motel','apartment','resort') or b=='hotel':return 'hotel'
 if t.get('office') not in ('',None,'no','vacant') or b=='office':return 'office'
 if a in ('townhall','courthouse','community_centre','post_office','police','fire_station','public_building','social_facility','theatre','cinema','arts_centre') or b in ('public','civic','government','transportation','train_station'):return 'civic'
 if t.get('craft') not in ('',None,'no') or b in ('industrial','warehouse'):return 'industrial'
 if b in ('retail','supermarket'):return 'retail' if b!='supermarket' else 'food_shop'
 if b in ('apartments','residential','house','detached','semidetached_house','terrace','dormitory'):return 'residential'
 return None
class Saved(World):
 def __init__(self,z,work):
  super().__init__(work/'source');self.z=z;self.names=set(z.namelist());self.root.mkdir(exist_ok=True,parents=True);self.hm={}
 def region(self,cx,cz,kind='region'):
  n=f'r.{cx//32}.{cz//32}.mca';p=self.root/n
  if not p.exists() and PREFIX+'region/'+n in self.names:
   with self.z.open(PREFIX+'region/'+n) as a,p.open('wb') as b:shutil.copyfileobj(a,b,1024*1024)
  return p
 def chunk(self,cx,cz):
  k=cx,cz
  if k not in self.chunks and len(self.chunks)>100:
   pop=next(iter(self.chunks));self.chunks.pop(pop);self.hm.pop(pop,None)
  return super().chunk(cx,cz)
 def surface(self,x,z):
  try:
   c=self.chunk(x//16,z//16);key=x//16,z//16
   if key not in self.hm:self.hm[key]=unpack_longs(get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE'),12,256).reshape(16,16)+int(get(c.d,'yPos',-127))*16-1
   y=int(self.hm[key][z%16,x%16]);b=c.get(x,y,z)
   if b in AIR:y,b=c.top(x,z)
   return y,b
  except (ValueError,TypeError,FileNotFoundError):return -9999,'air'
def roof(b):
 return (b.endswith('_concrete') or b.endswith('_terracotta') or b.endswith('_wool') or b.endswith('_slab') or b.endswith('_stairs') or b.endswith('_planks') or 'glass' in b or b in {'terracotta','smooth_stone','stone_bricks','bricks','mud_bricks','smooth_sandstone','quartz_block','smooth_quartz','calcite','iron_block','deepslate_tiles','polished_andesite'})
def sample(poly,cap=80):
 if poly.is_empty:return []
 x0,z0,x1,z1=poly.bounds
 x=np.arange(math.floor(x0),math.ceil(x1));z=np.arange(math.floor(z0),math.ceil(z1))
 if len(x)*len(z)>500000:return []
 xx,zz=np.meshgrid(x,z);mask=contains_xy(poly,xx+.5,zz+.5);p=np.column_stack((xx[mask],zz[mask]))
 if len(p)>cap:p=p[np.linspace(0,len(p)-1,cap,dtype=int)]
 return [tuple(map(int,v)) for v in p]
def run(base,work):
 assert sha(base)==BASE_SHA
 src=json.loads((work/'osm_interiors.json').read_text());near=json.loads((work/'osm_poi_buildings.json').read_text()) if (work/'osm_poi_buildings.json').exists() else {'provenance':{'status':'unavailable'},'buildings':[]}
 with zipfile.ZipFile(base) as z:
  one=json.loads(z.read(PREFIX+'arnis_one_world.json'));assert abs(one['scale']-1)<1e-8
  for a in one['areas']:
   x,zz=project(one,a['max_lat'],a['min_lon']);assert abs(x-a['min_x'])<1.1 and abs(zz-a['min_z'])<1.1
  rs=[n for n in z.namelist() if n.startswith(PREFIX+'region/') and n.endswith('.mca')];assert len(rs)==1432
  protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
  prior=len(protected);entity=set()
  for name in z.namelist():
   if name.startswith(PREFIX+'entities/') and name.endswith('.mca'):
    rx,rz=map(int,re.fullmatch(r'r\.(-?\d+)\.(-?\d+)\.mca',Path(name).name).groups())
    with z.open(name) as f:h=f.read(4096)
    for i,loc in enumerate(struct.unpack('>1024I',h)):
     if loc:entity.add((rx*32+i%32,rz*32+i//32))
  protected |= entity
  (work/'protected_chunks.txt').write_text(''.join(f'{x} {z}\n' for x,z in sorted(protected)))
  sw=Saved(z,work);pois=[p for p in src['pois'] if use(p['tags'],False)];pp=[Point(project(one,p['lat'],p['lon'])) for p in pois];tree=STRtree(pp) if pp else None
  ways={str(r['id']):r for r in near['buildings']};ways.update({str(r['id']):r for r in src['buildings']})
  cnt=collections.Counter();records=[];candidates=[]
  for key,b in ways.items():
   t=b['tags']
   if t.get('building') in ('no','construction','ruins','demolished'):continue
   poly=Polygon([project(one,lat,lon) for lon,lat in b['coords']])
   if not poly.is_valid or not 11<=poly.area<=45000:cnt['invalid_area']+=1;continue
   typ=use(t);scope='all';evidence='building_tag' if typ else None;name=t.get('name','');poi_id=None
   hits=[]
   if tree:
    for i in tree.query(poly,predicate='contains'):
     p=pois[int(i)];k=use(p['tags'],False)
     if k:hits.append((k,p))
   # For generic/residential/commercial footprints, a single consistent public
   # use inside the actual polygon applies only to the ground storey.
   kinds={k for k,p in hits}
   if len(kinds)==1 and (typ in (None,'residential','retail','office') or typ==next(iter(kinds))):
    k,p=hits[0]
    if typ!=k or not typ:
     typ=k;scope='ground';evidence='contained_poi';name=p['tags'].get('name') or name;poi_id=p['id']
   if len(kinds)>1 and typ in (None,'residential','retail','office'):cnt['conflicting_poi']+=1;continue
   if not typ:cnt['no_unambiguous_use']+=1;continue
   v={'osm_way_id':key,'category':typ,'evidence':evidence,'scope':scope,'name':name,'poi_node_id':poi_id,'area_m2':round(poly.area,1),'coordinates':b['coords'],'tags':t}
   x,zz=poly.centroid.coords[0];candidates.append((int(x//512),int(zz//512),v,poly));cnt['classified']+=1
  spans=collections.defaultdict(list);matched=[];rows=[]
  for i,(_,__,v,poly) in enumerate(sorted(candidates,key=lambda x:(x[0],x[1]))):
   p=sample(poly.buffer(-.55),64);ring=sample(poly.buffer(4).difference(poly.buffer(.9)),64)
   if len(p)<4:p=sample(poly,64)
   if len(p)<4 or len(ring)<5:v['status']='insufficient_samples';rows.append(v);continue
   actual=[sw.surface(a,b) for a,b in p];around=[sw.surface(a,b) for a,b in ring]
   gy=[yy for yy,b in around if -1610<yy<-1450 and 'leaves' not in b and not b.endswith('_log') and b not in AIR|{'water','lava'}]
   if len(gy)<5:v['status']='no_ground_reference';rows.append(v);continue
   g=float(np.percentile(gy,25));low=[yy for yy in gy if abs(yy-g)<=2]
   if len(low)<4:v['status']='unstable_ground';rows.append(v);continue
   g=round(float(np.median(low)));high=[yy for yy,b in actual if roof(b) and g+3<=yy<g+250]
   fraction=len(high)/len(p);v['roof_fraction']=round(fraction,3)
   if fraction<.82:v['status']='roof_mismatch';rows.append(v);continue
   h=float(np.percentile(high,90))
   if np.percentile(high,90)-np.percentile(high,10)>max(8,(h-g)*.25):v['status']='mixed_roof_height';rows.append(v);continue
   if sum(yy<=g+2 for yy in gy)/len(gy)<.30:v['status']='ambiguous_outside_ground';rows.append(v);continue
   cells=sample(poly.buffer(-.15),100000)
   if len(cells)<8:v['status']='too_small';rows.append(v);continue
   # Protected footprints are retained, even if only one protected chunk overlaps.
   if any((x//16,zz//16) in protected for x,zz in cells):v['status']='protected';rows.append(v);continue
   v['status']='matched';v['ground_y']=g;v['observed_roof_y']=round(h,1);v['id']=len(matched)+1;matched.append(v);rows.append(v);cnt['matched_'+v['category']]+=1
   local=collections.defaultdict(list)
   for x,zz in cells:local[(x//512,zz//512,zz%512)].append(x%512)
   for (rx,rz,lz),ls in local.items():
    ls=sorted(set(ls));start=last=ls[0]
    for x in ls[1:]+[9999]:
     if x!=last+1:
      spans[(rx,rz)].append((lz,start,last,v['id'],TYPES.index(v['category']),g,1 if v['scope']=='ground' else 0));start=x
     last=x
   # Several nearby regions may not have been read during sample checks.
   for rx,rz,_ in local:sw.region(rx*32,rz*32)
   if (i+1)%500==0:print('Source matching',i+1,'/',len(candidates),'matched',len(matched),flush=True)
  mask=work/'masks';mask.mkdir(exist_ok=True)
  for (rx,rz),ls in spans.items():(mask/f'r.{rx}.{rz}.tsv').write_text(''.join(' '.join(map(str,v))+'\n' for v in ls))
  cnt.update(collections.Counter(v['status'] for v in rows))
  report={'baseline_sha256':BASE_SHA,'source':src['provenance'],'supplemental_source':near['provenance'],'counts':dict(cnt),'protected_chunks':len(protected),'landmark_protected_chunks':prior,'entity_chunk_coordinates':len(entity),'regions_with_matched_footprints':len(spans),'terrain_region_count':len(rs),'exact_containment_only':True,'layout_inferred':True}
  write(work/'matched_buildings.json',matched);write(work/'source_validation.json',report)
  with (work/'building_use_audit.csv').open('w',newline='',encoding='utf-8') as f:
   fields=['osm_way_id','category','evidence','scope','name','poi_node_id','status','area_m2','roof_fraction','ground_y','observed_roof_y','id'];c=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');c.writeheader();c.writerows(rows)
  assert len(matched)>=100,report
  print('SOURCE MATCH VERIFIED',json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
