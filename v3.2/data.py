"""Public OSM source for building-use footprints and named public amenities."""
import json,sys,subprocess,datetime
from pathlib import Path
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
KEYS={'building','building:use','amenity','shop','tourism','office','leisure','healthcare','name','religion','craft','public_transport'}
def main(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 w,s,e,n=BBOX;b=f'({s},{w},{n},{e})'
 # Explicit typed buildings and public/commercial POIs. Generic building=yes is
 # included only where a public use is explicitly tagged on the same polygon.
 query='[out:json][timeout:120];(way["building"~"^(apartments|residential|house|detached|semidetached_house|terrace|hotel|commercial|retail|office|supermarket|school|kindergarten|university|college|hospital|clinic|church|cathedral|chapel|mosque|temple|public|civic|government|train_station|transportation|sports_hall|stadium|warehouse|industrial|library|restaurant|dormitory)$"]'+b+';way["building"][~"^(building:use|amenity|shop|tourism|office|leisure|healthcare|craft)$"~"."]'+b+';node[~"^(amenity|shop|tourism|office|leisure|healthcare|craft)$"~"."]'+b+';);out geom;'
 for url in ['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter']:
  try:
   p=out/'raw.json';subprocess.run(['curl','-fLsS','--max-time','145','-A','Aracaju-Minecraft-Interior-Audit/3.2','-G','--data-urlencode','data='+query,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark')
   ways=[];pois=[]
   for a in d['elements']:
    t={k:v for k,v in a.get('tags',{}).items() if k in KEYS}
    if a['type']=='way':
     coords=[[g['lon'],g['lat']] for g in a.get('geometry',[])]
     if len(coords)<4 or coords[0]!=coords[-1]:continue
     ways.append({'id':a['id'],'coords':coords,'tags':t})
    elif a['type']=='node':pois.append({'id':a['id'],'lon':a['lon'],'lat':a['lat'],'tags':t})
   assert len(ways)>100 and len(pois)>30,(len(ways),len(pois))
   provenance={'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':BBOX,'typed_building_ways':len(ways),'poi_nodes':len(pois),'attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','licence':'ODbL 1.0','limitations':'Explicitly tagged closed building ways and POI nodes only; no private room plans, surveys, or relation reconstruction.'}
   (out/'osm_interiors.json').write_text(json.dumps({'provenance':provenance,'buildings':ways,'pois':pois},ensure_ascii=False,separators=(',',':')))
   print('SOURCE',json.dumps(provenance),flush=True);return
  except Exception as e:print('Source attempt failed',str(e)[:250],flush=True)
 raise SystemExit('No validated source available')
if __name__=='__main__':main(sys.argv[1])
