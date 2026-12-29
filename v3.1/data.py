"""Public OSM source for actual street and bus-stop geometry; original tags ODbL."""
import json,sys,subprocess,datetime
from pathlib import Path
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
def main(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 w,s,e,n=BBOX;b=f'({s},{w},{n},{e})'
 q='[out:json][timeout:105];(way["highway"~"^(primary|secondary|tertiary|unclassified|residential|living_street|service|primary_link|secondary_link|tertiary_link)$"]'+b+';node["highway"="bus_stop"]'+b+';node["public_transport"="platform"]["bus"!="no"]'+b+';node["place"~"^(suburb|neighbourhood|quarter|village)$"]'+b+';);out geom;'
 for url in ['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter']:
  try:
   p=out/'raw.json';subprocess.run(['curl','-fLsS','--max-time','130','-A','Aracaju-Minecraft-Living-City/3.1','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark')
   ways=[];stops=[];places=[]
   for a in d['elements']:
    t=a.get('tags',{})
    if a['type']=='way':
     if t.get('access') in ('private','no') or t.get('motor_vehicle') in ('private','no') or t.get('service') in ('parking_aisle','driveway','drive-through','emergency_access'):continue
     if len(a.get('nodes',[]))!=len(a.get('geometry',[])):continue
     ways.append({'id':a['id'],'nodes':a['nodes'],'coords':[[g['lon'],g['lat']] for g in a['geometry']],'tags':{k:v for k,v in t.items() if k in ('highway','name','oneway','junction','lanes','width','surface','bridge','tunnel','access','service')}})
    elif a['type']=='node':
     row={'id':a['id'],'lon':a['lon'],'lat':a['lat'],'tags':{k:v for k,v in t.items() if k in ('name','ref','place','highway','public_transport','bus','shelter','bench')}}
     if t.get('place'):places.append(row)
     elif t.get('highway')=='bus_stop' or t.get('bus')=='yes':stops.append(row)
   assert len(ways)>500 and len(stops)>0,(len(ways),len(stops))
   provenance={'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'road_ways':len(ways),'bus_stops':len(stops),'named_places':len(places),'attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','licence':'ODbL 1.0'}
   (out/'osm_streets.json').write_text(json.dumps({'provenance':provenance,'ways':ways,'stops':stops,'places':places},ensure_ascii=False,separators=(',',':')))
   print('SOURCE',json.dumps(provenance),flush=True);return
  except Exception as e:print('Source attempt failed',str(e)[:250],flush=True)
 raise SystemExit('No validated street source available')
if __name__=='__main__':main(sys.argv[1])
