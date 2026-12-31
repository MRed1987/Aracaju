from pathlib import Path
import sys,json,zipfile
sys.path.insert(0,'v5.0')
import streets
BASE='cd27e74196d0a6c20e117b19df061fb50074af5d07c79e0aec7e1ddbf7c07218'
def extract(base,out):
 streets.BASE=BASE
 streets.run(base,out)
 z=zipfile.ZipFile(base)
 one=json.loads(z.read(streets.PREFIX+'arnis_one_world.json'))
 data=json.loads(z.read('osm_neighborhoods.json'))
 drives={};gardens={}
 for f in data['features']+json.loads(z.read('osm_streets.json'))['ways']:
  t=f['tags']
  if not f.get('coords'):continue
  if t.get('service')=='driveway' or t.get('leisure')=='garden':
   store=drives if t.get('service')=='driveway' else gardens
   store[str(f['id'])]=[streets.project(one,lat,lon) for lon,lat in f['coords']]
 print('Mapped drives and gardens',len(drives),len(gardens))
 (out/'sites.json').write_text(json.dumps(dict(drives=drives,gardens=gardens)))
if __name__=='__main__':extract(Path(sys.argv[1]),Path(sys.argv[2]))
