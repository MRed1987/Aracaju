"""Audit actual v3.8 world and exact OSM footprints for two historic buildings."""
from pathlib import Path
import sys,json,math,zipfile,collections,importlib.util
import numpy as np
from shapely import Polygon,Point,contains_xy
HERE=Path(__file__).resolve().parent
p=HERE.parent/('v3.7' if (HERE.parent/'v3.7').exists() else 'v37')/'audit.py'
spec=importlib.util.spec_from_file_location('audit37',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Saved,project,sourcegeom,sha,PREFIX,extract,colors=a.Saved,a.project,a.sourcegeom,a.sha,a.PREFIX,a.extract,a.colors
BASE_SHA='ca858ecff2584387397735577e3212f26553b7db256561b1d1b0dcb120c752e4'
LABELS={'museu':'Museu da Gente Sergipana','alfandega':'Centro Cultural de Aracaju'}
BOUNDS={'museu':(6066,6152,-10546,-10484,-1585,-1540),'alfandega':(5985,6063,-11481,-11413,-1585,-1540)}
IDS={'museu':('relation',12006554),'alfandega':('way',365709069)}
GROUND={'museu':-1578,'alfandega':-1577}
def run(base,out,src):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial');features={(r['type'],r['id']):r for r in json.loads(src.read_text())['features']};report={}
 for k,b in BOUNDS.items():
  g=GROUND[k];f=features[IDS[k]];geom=sourcegeom(f,one);assert geom.is_valid and geom.geom_type=='Polygon' and geom.area>900
  v,n,e=extract(world,b);x0,x1,z0,z1,y0,y1=b
  i={'name':LABELS[k],'bounds':b,'origin':[y0,z0,x0],'ground_y':g,'shape':list(v.shape),'entity_tags':dict(collections.Counter(t for r in e for t in r['tags'])),'mapped_outline':list(geom.exterior.coords),'osm_type':f['type'],'osm_id':f['id'],'area_m2':geom.area,'front':'east' if k=='museu' else 'west','footprint_cells':int(sum(geom.covers(Point(x+.5,zz+.5)) for x in range(x0,x1) for zz in range(z0,z1)))}
  report[k]=i
  np.savez_compressed(out/(k+'.npz'),v=v,names=np.array(n));(out/(k+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False))
  a.audit_image(out/(k+'_audit.png'),k,i,v,n,e)
  print(k,json.dumps(i,ensure_ascii=False),flush=True)
 (out/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));(out/'projection.json').write_text(json.dumps(one))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
