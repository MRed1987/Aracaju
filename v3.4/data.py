"""Public OSM source for residential footprints, architecture and plot boundaries.
No addresses, residents, or personal identifiers are collected.
"""
import json,sys,datetime,collections,subprocess
from pathlib import Path
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
KEYS={'building','building:use','building:levels','building:material','building:colour','building:part','height','roof:shape','roof:material','roof:colour','roof:height','roof:levels','balcony','building:architecture','barrier','material','fence_type','wall','gate','surface','highway','service','leisure','landuse','natural','access','place','name','genus','species'}
def fetch(q,out,label):
 for url in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'):
  try:
   p=out/(label+'.raw.json');subprocess.run(['curl','-fLsS','--max-time','170','-A','Aracaju-Minecraft-Neighborhoods/3.4','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark');p.unlink(missing_ok=True)
   return d['elements'],{'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'label':label,'elements':len(d['elements'])}
  except Exception as e:print('Source attempt failed',label,str(e)[:250],flush=True)
 raise RuntimeError('No valid public source '+label)
def main(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 w,s,e,n=BBOX
 buildings={};features={};points={};provenance=[]
 # All closed building ways, including generic outlines. Split only latitude;
 # duplicates on tile boundaries are deduplicated by actual OSM way id.
 for i in range(4):
  lo=s+(n-s)*i/4;hi=s+(n-s)*(i+1)/4;b=f'({lo},{w},{hi},{e})'
  q='[out:json][timeout:135];way["building"]'+b+';out geom;'
  es,pr=fetch(q,out,'buildings_'+str(i));provenance.append(pr)
  for a in es:
   t={k:v for k,v in a.get('tags',{}).items() if k in KEYS and k!='name'}
   if t.get('building') in (None,'no','construction','ruins','demolished'):continue
   coords=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
   if len(coords)<4 or coords[0]!=coords[-1]:continue
   buildings[a['id']]={'id':a['id'],'tags':t,'coords':coords}
  print('BUILDING TILE',i,len(es),'unique closed buildings',len(buildings),flush=True)
 b=f'({s},{w},{n},{e})'
 q='[out:json][timeout:135];(way["barrier"~"^(wall|fence|hedge|retaining_wall)$"]'+b+';node["barrier"~"^(gate|lift_gate|swing_gate|entrance)$"]'+b+';way["highway"="service"]["service"="driveway"]'+b+';way["leisure"="garden"]'+b+';way["landuse"~"^(residential|grass)$"]'+b+';node["place"~"^(suburb|neighbourhood|quarter|village)$"]'+b+';way["place"~"^(suburb|neighbourhood|quarter|village)$"]'+b+';);out geom;'
 es,pr=fetch(q,out,'plots');provenance.append(pr)
 for a in es:
  t={k:v for k,v in a.get('tags',{}).items() if k in KEYS and (k!='name' or a.get('tags',{}).get('place'))}
  if a['type']=='node':points[a['id']]={'id':a['id'],'lat':a['lat'],'lon':a['lon'],'tags':t}
  elif a['type']=='way':
   coords=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
   if len(coords)>=2:features[a['id']]={'id':a['id'],'coords':coords,'tags':t}
 assert len(buildings)>1000 and len(features)>10,(len(buildings),len(features))
 types=collections.Counter(w['tags'].get('building','?') for w in buildings.values());kinds=collections.Counter(w['tags'].get('barrier') or w['tags'].get('service') or w['tags'].get('leisure') or w['tags'].get('landuse') or w['tags'].get('place') for w in features.values());pk=collections.Counter(x['tags'].get('barrier') or x['tags'].get('place') for x in points.values())
 prov={'source_queries':provenance,'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'closed_building_ways':len(buildings),'plot_ways':len(features),'plot_points':len(points),'building_types':dict(types),'plot_types':dict(kinds),'point_types':dict(pk),'licence':'ODbL 1.0','attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','limitations':'Public OSM closed building ways and mapped plot features; no private address records, imagery or surveyed facade details.'}
 (out/'osm_neighborhoods.json').write_text(json.dumps({'provenance':prov,'buildings':list(buildings.values()),'features':list(features.values()),'points':list(points.values())},ensure_ascii=False,separators=(',',':')))
 print('NEIGHBORHOOD SOURCE',json.dumps(prov),flush=True)
if __name__=='__main__':main(sys.argv[1])
