"""Public building and landmark source data; no residential names or personal records."""
from pathlib import Path
import json,sys,datetime,collections,subprocess
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
KEYS={'name','official_name','alt_name','building','building:use','building:levels','building:material','building:colour','building:architecture','height','roof:shape','roof:material','roof:colour','roof:height','roof:levels','amenity','shop','tourism','historic','heritage','religion','denomination','leisure','office','craft','place','man_made','access','entrance','opening_hours','covered','location','type'}
PUBLIC={'church','cathedral','chapel','temple','mosque','synagogue','public','civic','government','school','kindergarten','university','college','hospital','clinic','commercial','retail','supermarket','office','museum','theatre','theater','library','transportation','train_station','hangar','sports_hall','stadium','hotel','pavilion','marketplace','restaurant','religious','industrial'}
RES={'house','apartments','residential','detached','semidetached_house','terrace','dormitory','bungalow','static_caravan','hut','cabin','farm'}
AMENITIES='place_of_worship|school|kindergarten|university|college|library|townhall|courthouse|community_centre|post_office|police|fire_station|public_building|social_facility|theatre|cinema|arts_centre|museum|marketplace|hospital|clinic|pharmacy|doctors|dentist|veterinary|restaurant|cafe|fast_food|bank|bus_station|ferry_terminal'
def public(t):
 return t.get('building') in PUBLIC or t.get('building:use') in PUBLIC or t.get('amenity') in AMENITIES.split('|') or bool(t.get('shop')) or t.get('tourism') in ('museum','gallery','attraction','hotel','viewpoint','artwork') or t.get('historic') in ('monument','memorial','building','castle','ruins','wayside_shrine','archaeological_site') or t.get('place')=='square' or t.get('office') in ('government','administrative','association','company','educational_institution')
def fetch(q,out,label):
 for url in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'):
  try:
   p=out/(label+'.raw.json');subprocess.run(['curl','-fLsS','--max-time','170','-A','Aracaju-Minecraft-Civic/3.6','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark');p.unlink(missing_ok=True)
   return d['elements'],{'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'label':label,'elements':len(d['elements'])}
  except Exception as e:print('Source attempt failed',label,str(e)[:250],flush=True)
 raise RuntimeError('No valid public source '+label)
def rec(a,allow_name=True):
 t={k:v for k,v in a.get('tags',{}).items() if k in KEYS and (allow_name or k not in ('name','official_name','alt_name','opening_hours'))}
 r={'id':a['id'],'type':a['type'],'tags':t}
 if a['type']=='node':r.update(lat=a['lat'],lon=a['lon'])
 elif a['type']=='way':r['coords']=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
 elif a['type']=='relation':r['members']=[{'role':m.get('role',''),'coords':[[g['lon'],g['lat']] for g in m.get('geometry',[])]} for m in a.get('members',[]) if m.get('type')=='way' and m.get('geometry')]
 return r
def main(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 w,s,e,n=BBOX;b=f'({s},{w},{n},{e})';buildings={};features={};provenance=[]
 for i in range(4):
  lo=s+(n-s)*i/4;hi=s+(n-s)*(i+1)/4;q=f'[out:json][timeout:135];way["building"]({lo},{w},{hi},{e});out geom;'
  es,pr=fetch(q,out,'buildings_'+str(i));provenance.append(pr)
  for a in es:
   t=a.get('tags',{})
   if t.get('building') in RES|{'no','construction','ruins','demolished','garage','garages','roof','carport','shed','service','transformer_tower'}:continue
   r=rec(a,public(t));cs=r.get('coords',[])
   if len(cs)>3 and cs[0]==cs[-1]:buildings[a['id']]=r
  print('BUILDINGS',i,len(buildings),flush=True)
 for label,filters in [('public',[f'["amenity"~"^({AMENITIES})$"]','["tourism"~"^(museum|gallery|attraction|hotel|viewpoint|artwork)$"]','["historic"~"^(monument|memorial|building|castle|ruins|wayside_shrine|archaeological_site)$"]','["place"="square"]','["office"~"^(government|administrative|association|educational_institution)$"]']),('commerce',['["shop"]','["building"~"^(retail|commercial|supermarket|public|civic|religious|church|cathedral|museum|school|university|government|library)$"]'])]:
  q='[out:json][timeout:135];('+''.join(typ+f+b+';' for f in filters for typ in ('node','way','relation'))+');out geom;'
  es,pr=fetch(q,out,label);provenance.append(pr)
  for a in es:
   t=a.get('tags',{})
   if not public(t) or t.get('shop') in ('no','vacant','closed'):continue
   if t.get('access') in ('private','no') or t.get('building') in RES:continue
   r=rec(a);features[(a['type'],a['id'])]=r
 types=collections.Counter(a['tags'].get('amenity') or a['tags'].get('shop') or a['tags'].get('tourism') or a['tags'].get('historic') or a['tags'].get('place') or a['tags'].get('office') or a['tags'].get('building') for a in features.values())
 prov={'source_queries':provenance,'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'eligible_nonresidential_or_unclassified_building_ways':len(buildings),'public_features':len(features),'feature_types':dict(types),'licence':'ODbL 1.0','attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','limitations':'Public OSM data; generic building outlines used only when independently matched to public-use feature. No private residential names or addresses.'}
 assert len(buildings)>1000 and len(features)>300
 (out/'osm_public_buildings.json').write_text(json.dumps({'provenance':prov,'buildings':list(buildings.values()),'features':list(features.values())},ensure_ascii=False,separators=(',',':')))
 print('PUBLIC BUILDING SOURCE',json.dumps(prov),flush=True)
if __name__=='__main__':main(sys.argv[1])
