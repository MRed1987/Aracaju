"""Public OSM data, with clear source provenance and bounded retrieval.
The extracted tag database is ODbL 1.0; original data (c) OSM contributors.
"""
import json,sys,subprocess,urllib.parse,datetime,os
from pathlib import Path
KEYS={'height','building:levels','roof:shape','roof:material','roof:colour','building:colour','building:material','roof:height','building:use'}
BBOX=(-37.17401007884344,-11.162040375272229,-37.032989921156556,-10.861883126317474)
def wanted(t):return t.get('building') not in (None,'no','construction','ruins') and any(k in t for k in KEYS)
def reduce(id,t,coords):
 if not wanted(t) or len(coords)<4:return None
 w,s,e,n=BBOX
 if max(a for a,b in coords)<w or min(a for a,b in coords)>e or max(b for a,b in coords)<s or min(b for a,b in coords)>n:return None
 if coords[0]!=coords[-1]:return None
 return {'id':str(id),'tags':{k:v for k,v in t.items() if k in KEYS|{'building','name','building:part'}},'coordinates':coords}
def overpass(out):
 w,s,e,n=BBOX
 q=f'[out:json][timeout:90];way["building"][~"^(height|building:levels|roof:shape|roof:material|roof:colour|building:colour|building:material|roof:height|building:use)$"~"."]({s},{w},{n},{e});out geom;'
 for url in ['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter']:
  try:
   p=out/'overpass.json'
   subprocess.run(['curl','-fLsS','--max-time','110','-A','Aracaju-Minecraft-Architecture-Audit/3.0','-G','--data-urlencode','data='+q,url,'-o',str(p)],check=True)
   d=json.loads(p.read_text());assert not d.get('remark'),d.get('remark')
   items=[reduce(e['id'],e.get('tags',{}),[(v['lon'],v['lat']) for v in e.get('geometry',[])]) for e in d['elements']]
   items=[i for i in items if i];assert len(items)>0
   return items,{'source':url,'source_timestamp':d.get('osm3s',{}).get('timestamp_osm_base'),'query_bbox':BBOX,'coverage':'all returned tagged closed building ways in bounding box'}
  except Exception as e:print('Overpass unavailable:',str(e)[:250],flush=True)
 return [],{}
def geofabrik(out):
 p=out/'nordeste.osm.pbf';url='https://download.geofabrik.de/south-america/brazil/nordeste-latest.osm.pbf'
 try:
  subprocess.run(['curl','-fLsS','--retry','1','--max-time','220','-A','Aracaju-Minecraft-Architecture-Audit/3.0',url,'-o',str(p)],check=True)
  import osmium
  items=[]
  class Handler(osmium.SimpleHandler):
   def way(self,w):
    t=dict(w.tags)
    if not wanted(t):return
    try:
     coords=[(n.lon,n.lat) for n in w.nodes]
     r=reduce(w.id,t,coords)
     if r:items.append(r)
    except osmium.InvalidLocationError:pass
  # Read the official extract in one pass. Prefer a local clipped file when osmium-tool is available.
  clip=out/'aracaju.osm.pbf'
  if subprocess.run(['bash','-c','command -v osmium >/dev/null']).returncode==0:
   subprocess.run(['osmium','extract','-b',','.join(map(str,BBOX)),str(p),'-o',str(clip),'--overwrite'],check=True)
  h=Handler();h.apply_file(str(clip if clip.exists() else p),locations=True,idx='flex_mem')
  source={'source':url,'query_bbox':BBOX,'coverage':'tagged closed building ways in clipped official Geofabrik extract','extract_bytes':p.stat().st_size}
  return items,source
 except Exception as e:print('Geofabrik unavailable:',str(e)[:300],flush=True);return [],{}
 finally:
  p.unlink(missing_ok=True)
  (out/'aracaju.osm.pbf').unlink(missing_ok=True)
def main(out):
 out=Path(out);out.mkdir(exist_ok=True,parents=True)
 rows,src=overpass(out)
 if not rows:rows,src=geofabrik(out)
 source={**src,'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'licence':'ODbL 1.0','attribution':'© OpenStreetMap contributors; https://www.openstreetmap.org/copyright','tagged_closed_ways':len(rows),'status':'available' if rows else 'unavailable'}
 (out/'osm_architecture.json').write_text(json.dumps({'provenance':source,'buildings':rows},ensure_ascii=False,separators=(',',':')))
 print('OPEN DATA',json.dumps(source),flush=True)
if __name__=='__main__':main(sys.argv[1])
