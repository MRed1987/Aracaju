"""Public landscape and recreation geometry, no private personal information."""
from pathlib import Path
import json,sys,datetime,collections,subprocess
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
KEYS={'name','natural','wetland','water','waterway','landuse','leisure','sport','surface','lit','access','boundary','protect_class','man_made','highway','footway','bridge','tunnel','amenity','tourism','genus','species','leaf_type','leaf_cycle','height','circumference','diameter_crown','covered','location','area','type','opening_hours'}
def fetch(q,out,label):
 for url in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'):
  try:
   p=out/(label+'.raw.json');subprocess.run(['curl','-fLsS','--max-time','170','-A','Aracaju-Minecraft-Landscape/3.5','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark');p.unlink(missing_ok=True)
   return d['elements'],{'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'label':label,'elements':len(d['elements'])}
  except Exception as e:print('Source attempt failed',label,str(e)[:250],flush=True)
 raise RuntimeError('No valid public source '+label)
def main(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 w,s,e,n=BBOX;b=f'({s},{w},{n},{e})';features={};points={};provenance=[]
 filters=['["leisure"~"^(park|garden|pitch|playground|sports_centre|stadium|track|fitness_station|dog_park|nature_reserve|swimming_pool)$"]','["natural"~"^(wetland|wood|scrub|grassland|water|beach|sand|heath)$"]','["landuse"~"^(forest|grass|recreation_ground|meadow|village_green)$"]','["waterway"="riverbank"]','["boundary"="protected_area"]']
 for label,flt in [('recreation',filters[:1]),('habitats',filters[1:])]:
  q='[out:json][timeout:135];('+''.join(typ+f+b+';' for f in flt for typ in ('way','relation'))+');out geom;'
  es,pr=fetch(q,out,label);provenance.append(pr)
  for a in es:
   t={k:v for k,v in a.get('tags',{}).items() if k in KEYS}
   rec={'id':a['id'],'type':a['type'],'tags':t}
   if a['type']=='way':rec['coords']=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
   elif a['type']=='relation':rec['members']=[{'role':m.get('role',''),'coords':[[g['lon'],g['lat']] for g in m.get('geometry',[])]} for m in a.get('members',[]) if m.get('type')=='way' and m.get('geometry')]
   features[(a['type'],a['id'])]=rec
 # Explicit outdoor features, trees and paths. No private addresses or names attached to homes.
 q='[out:json][timeout:135];(node["natural"="tree"]'+b+';node["leisure"~"^(playground|fitness_station|pitch)$"]'+b+';node["amenity"~"^(drinking_water|bbq|fountain|shelter|bench)$"]'+b+';node["tourism"~"^(picnic_site|viewpoint)$"]'+b+';way["highway"~"^(footway|path|cycleway|pedestrian)$"]'+b+';way["man_made"~"^(pier|boardwalk)$"]'+b+';);out geom;'
 es,pr=fetch(q,out,'outdoor');provenance.append(pr)
 for a in es:
  t={k:v for k,v in a.get('tags',{}).items() if k in KEYS}
  if a['type']=='node':points[a['id']]={'id':a['id'],'type':'node','lat':a['lat'],'lon':a['lon'],'tags':t}
  elif a['type']=='way':
   cs=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
   if len(cs)>1:features[('way',a['id'])]={'id':a['id'],'type':'way','coords':cs,'tags':t}
 types=collections.Counter(a['tags'].get('leisure') or a['tags'].get('natural') or a['tags'].get('landuse') or a['tags'].get('highway') or a['tags'].get('man_made') or a['tags'].get('waterway') or a['tags'].get('boundary') for a in features.values())
 prov={'source_queries':provenance,'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'features':len(features),'points':len(points),'feature_types':dict(types),'licence':'ODbL 1.0','attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','limitations':'Public OSM geometries and tags; no imagery, private home/owner records or exact planting survey.'}
 assert len(features)>300 and len(points)>20
 (out/'osm_landscape.json').write_text(json.dumps({'provenance':prov,'features':list(features.values()),'points':list(points.values())},ensure_ascii=False,separators=(',',':')))
 print('LANDSCAPE SOURCE',json.dumps(prov),flush=True)
if __name__=='__main__':main(sys.argv[1])
