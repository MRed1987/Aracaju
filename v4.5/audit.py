"""Audit exact public craft/cultural footprints in the published v4.4 save."""
import sys,math,json,zipfile,importlib.util
from pathlib import Path
import numpy as np
from PIL import Image
from shapely import contains_xy
HERE=Path(__file__).resolve().parent
p=HERE.parent/('v4.4' if (HERE.parent/'v4.4').exists() else 'v44')/'audit.py'
spec=importlib.util.spec_from_file_location('audit43',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Saved,project,sourcegeom,sha,PREFIX,extract,colors=a.Saved,a.project,a.sourcegeom,a.sha,a.PREFIX,a.extract,a.colors
from planner import route_points
BASE_SHA='d65995c562e01b94a8ea920d06195134af9e8b85eb0fd3d0f8343e69283f9b03'
SITES={'celi':390164413,'ibis':529097592,'praiaemar':390164375,'viamar':390164388,'rainha':849309054,'coco':390164365}
def run(base,out):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial');public=json.loads(z.read('osm_public_buildings.json'))
 traffic,walk=route_points(z);source=[];metadata={}
 for k,id in SITES.items():
  f=next(f for f in public['buildings'] if f['id']==id);g=sourcegeom(f,one);source.append(f)
  assert g.geom_type=='Polygon';y0,y1=-1596,-1460
  a0,b0,a1,b1=g.bounds;x0,x1,z0,z1=math.floor(a0)-14,math.ceil(a1)+14,math.floor(b0)-14,math.ceil(b1)+14
  X,Z=np.meshgrid(np.arange(x0,x1)+.5,np.arange(z0,z1)+.5);positions=np.column_stack((X.ravel(),Z.ravel()))
  mask=contains_xy(g,X,Z);core=contains_xy(g.buffer(-2),X,Z);fringe=contains_xy(g.buffer(2.1),X,Z)
  other=np.zeros(X.shape,bool)
  for o in public['buildings']:
   if o['id']==id:continue
   q=sourcegeom(o,one)
   if q is not None and q.geom_type in ('Polygon','MultiPolygon') and not (q.bounds[0]>x1 or q.bounds[2]<x0 or q.bounds[1]>z1 or q.bounds[3]<z0):other|=contains_xy(q.buffer(.5),X,Z)
  v,n,e=extract(world,(x0,x1,z0,z1,y0,y1));dt=traffic.query(positions)[0].reshape(X.shape).astype('float32');dw=walk.query(positions)[0].reshape(X.shape).astype('float32')
  protect=np.zeros(X.shape,bool)
  retired=[]
  for en in e:
   x,Y,zz=en['pos'];tags=set(en['tags']);
   if False and x0<=x<x1 and z0<=zz<z1 and mask[int(math.floor(zz))-z0,int(math.floor(x))-x0] and en['id'] in ('minecraft:item_display','minecraft:text_display') and tags&{'interior32_furniture','public36_interior_retail_shelf','public36_interior_reception_desk','aracaju_v43'} and -1580<=Y<=-1563:
    retired.append(en);continue
   tr=en['transformation'];r=max(3,math.sqrt(sum(float(q)**2 for q in tr.get('scale',[])))+math.sqrt(sum(float(q)**2 for q in tr.get('translation',[])))+4)
   protect|=(X-x)**2+(Z-zz)**2<=r*r
  np.savez_compressed(out/(k+'.npz'),v=v,names=np.array(n),mask=mask,core=core,protect=protect,traffic=dt,walk=dw,fringe=fringe,other=other)
  (out/(k+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False))
  metadata[k]={'origin':[y0,z0,x0],'bounds':[x0,x1,z0,z1,y0,y1],'feature':f,'geometry':g.__geo_interface__,'entity_count':len(e),'mask_cells':int(mask.sum()),'protected_cells':int((mask&protect).sum()),'retire':retired}
  top=np.max(np.where(v>0,np.arange(v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0);zz,xx=np.indices(top.shape);palette=np.array([colors(b) for b in n],np.uint8);img=palette[v[np.maximum(top,0),zz,xx]]
  img[mask]=np.round(.72*img[mask]+.28*np.array([255,207,80])).astype(np.uint8);img[protect]=np.round(.65*img[protect]+.35*np.array([178,70,200])).astype(np.uint8)
  Image.fromarray(img).resize((img.shape[1]*4,img.shape[0]*4),Image.Resampling.NEAREST).save(out/(k+'_audit.png'))
  print(k,'area',int(mask.sum()),'protected',int((mask&protect).sum()),'entities',len(e),'levels',[(y,int(np.sum((v[y-y0]>0)&mask))) for y in range(-1585,-1530)],flush=True)
 (out/'audit.json').write_text(json.dumps(metadata,ensure_ascii=False))
 (out/'hotel_source.json').write_text(json.dumps({'attribution':'© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright','source':public['provenance'],'features':source},ensure_ascii=False))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
