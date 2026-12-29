"""Find generic building outlines near mapped public/commercial POIs.
Only exact polygon containment is used later, never nearest-building guessing."""
import sys,json,subprocess,datetime
from pathlib import Path
from data import BBOX,KEYS
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
w,s,e,n=BBOX;b=f'({s},{w},{n},{e})'
q='[out:json][timeout:105];node[~"^(amenity|shop|tourism|office|leisure|healthcare|craft)$"~"."]'+b+'->.pois;way["building"](around.pois:8);out geom;'
for url in ['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter']:
 try:
  p=out/'nearby_raw.json';subprocess.run(['curl','-fLsS','--max-time','130','-A','Aracaju-Minecraft-Interior-Audit/3.2','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
  d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark')
  ways=[]
  for a in d['elements']:
   t={k:v for k,v in a.get('tags',{}).items() if k in KEYS};coords=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
   if len(coords)>=4 and coords[0]==coords[-1]:ways.append({'id':a['id'],'coords':coords,'tags':t})
  assert len(ways)>100
  provenance={'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'nearby_building_ways':len(ways),'licence':'ODbL 1.0','attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','status':'available'}
  (out/'osm_poi_buildings.json').write_text(json.dumps({'provenance':provenance,'buildings':ways},ensure_ascii=False,separators=(',',':')));print('NEARBY SOURCE',json.dumps(provenance),flush=True);break
 except Exception as e:print('Source attempt failed',str(e)[:250],flush=True)
else:
 (out/'osm_poi_buildings.json').write_text(json.dumps({'provenance':{'status':'unavailable','nearby_building_ways':0},'buildings':[]}))
