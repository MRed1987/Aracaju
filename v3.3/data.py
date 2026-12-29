"""Public OSM street furniture, crossing, utilities and sidewalk-specific attributes."""
import json,sys,subprocess,datetime,collections
from pathlib import Path
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
KEYS={'highway','name','ref','crossing','crossing:markings','crossing:signals','crossing_ref','traffic_sign','traffic_signals','traffic_signals:direction','lit','sidewalk','sidewalk:left','sidewalk:right','sidewalk:both','cycleway','surface','bridge','tunnel','layer','lanes','width','oneway','junction','access','service','amenity','shelter','bench','public_transport','bus','natural','genus','species','leaf_type','leaf_cycle','power','height','cables','material','lamp_type','parking','parking:lane:both','parking:lane:left','parking:lane:right','parking:both','parking:left','parking:right','bicycle_parking'}
def main(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 w,s,e,n=BBOX;b=f'({s},{w},{n},{e})'
 q='[out:json][timeout:135];(node["highway"~"^(street_lamp|crossing|traffic_signals|bus_stop|give_way|stop)$"]'+b+';node["amenity"~"^(bench|waste_basket|bicycle_parking|shelter|drinking_water|telephone)$"]'+b+';node["natural"="tree"]'+b+';node["power"~"^(pole|tower)$"]'+b+';node["public_transport"="platform"]["bus"="yes"]'+b+';way["highway"~"^(primary|secondary|tertiary|unclassified|residential|living_street|service|primary_link|secondary_link|tertiary_link|footway|pedestrian|cycleway)$"][~"^(lit|sidewalk|sidewalk:left|sidewalk:right|sidewalk:both|parking:left|parking:right|parking:both|parking:lane:left|parking:lane:right|parking:lane:both|crossing)$"~"."]'+b+';way["power"~"^(minor_line|line)$"]'+b+';way["amenity"="parking"]'+b+';);out geom;'
 for url in ['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter']:
  try:
   p=out/'raw.json';subprocess.run(['curl','-fLsS','--max-time','160','-A','Aracaju-Minecraft-Streetscape/3.3','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark')
   points=[];ways=[];cnt=collections.Counter()
   for a in d['elements']:
    t={k:v for k,v in a.get('tags',{}).items() if k in KEYS}
    if a['type']=='node':
     points.append({'id':a['id'],'lon':a['lon'],'lat':a['lat'],'tags':t})
     cnt[t.get('highway') or t.get('amenity') or t.get('natural') or t.get('power') or 'platform']+=1
    elif a['type']=='way' and len(a.get('nodes',[]))==len(a.get('geometry',[])) and len(a['nodes'])>=2:
     ways.append({'id':a['id'],'nodes':a['nodes'],'coords':[[g['lon'],g['lat']] for g in a['geometry']],'tags':t})
   assert len(points)>100 and len(ways)>50,(len(points),len(ways))
   prov={'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'point_features':len(points),'tagged_ways':len(ways),'point_counts':dict(cnt),'licence':'ODbL 1.0','attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','limitations':'Public OSM features and tagged ways only; positions not surveyed; no imagery used.'}
   (out/'osm_streetscape.json').write_text(json.dumps({'provenance':prov,'points':points,'ways':ways},ensure_ascii=False,separators=(',',':')))
   print('SOURCE',json.dumps(prov),flush=True);return
  except Exception as e:print('Source attempt failed',str(e)[:250],flush=True)
 raise SystemExit('No validated source')
if __name__=='__main__':main(sys.argv[1])
