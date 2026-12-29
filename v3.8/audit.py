"""Resolve a duplicate named POI against the mapped palace footprint and audit real saved geometry."""
from pathlib import Path
import sys,json,math,zipfile,collections
import numpy as np
from shapely import Polygon,Point,contains_xy
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/('v3.7' if (HERE.parent/'v3.7').exists() else 'v37')))
# Import the v3.7 module under unique name rather than this script's name.
import importlib.util
spec=importlib.util.spec_from_file_location('audit37',sys.path[0]+'/audit.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
Saved,project,sourcegeom,sha,PREFIX,extract,colors=a.Saved,a.project,a.sourcegeom,a.sha,a.PREFIX,a.extract,a.colors
BASE_SHA='e40707004fafc87645fee535a43de57ff861c2fab3b89446c57812195fed96c5'
LABELS={'palacio':'Palácio Olímpio Campos','salvador':'Igreja de São Salvador','catedral':'Catedral Metropolitana'}
BOUNDS={'palacio':(5818,5942,-11031,-10960,-1583,-1538),'salvador':(5924,5951,-11206,-11157,-1578,-1538),'catedral':(5624,5686,-10993,-10955,-1578,-1529)}
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',s)
def render(path,k,info,v,names,ents):
 x0,x1,z0,z1,y0,y1=info['bounds'];g=info['ground_y'];p=np.array([colors(b) for b in names],np.uint8)
 heights=np.max(np.where(v>0,np.arange(v.shape[0])[:,None,None],-1),axis=0);zz,xx=np.indices(heights.shape)
 top=p[v[np.maximum(heights,0),zz,xx]]
 im=Image.new('RGB',(1800,1020),'#142b30');d=ImageDraw.Draw(im);d.text((20,18),LABELS[k]+' | Saved architecture audit',font=font(34,True),fill='white')
 d.text((20,64),f'North up • block origin ({x0}, {z0}) • baseline ground {g} • v3.7.0',font=font(19),fill='#b9d1da')
 sc=min(7,540/top.shape[1],520/top.shape[0]);ox,oz=20,125
 def panel(arr,xy,lab,s=None):
  ar=Image.fromarray(np.uint8(arr));sc2=s or min(540/ar.width,520/ar.height);ar=ar.resize((max(1,int(ar.width*sc2)),max(1,int(ar.height*sc2))),Image.Resampling.NEAREST);im.paste(ar,xy);d.text((xy[0],xy[1]-26),lab,font=font(18),fill='white')
 panel(top,(ox,oz),'actual saved roof/top surfaces',sc)
 fl=p[v[max(0,min(v.shape[0]-1,g+1-y0))]];panel(fl,(615,125),f'floor slice y={g+1}',sc)
 tagtop=top.copy()
 for e in ents:
  X=int(math.floor(e['pos'][0]))-x0;Z=int(math.floor(e['pos'][2]))-z0
  if 0<=X<top.shape[1] and 0<=Z<top.shape[0]:tagtop[Z,X]=[249,190,43]
 panel(tagtop,(1210,125),'entity anchors (gold)',sc)
 for i,(X,Z) in enumerate(info.get('mapped_outline',[])):
  pts=[(ox+(a-x0)*sc,oz+(b-z0)*sc) for a,b in info['mapped_outline']];d.line(pts,fill='#48e1fc',width=4);break
 if k=='palacio':
  for key,col in [('conflicting_node','#ef6f63'),('independent_wikimedia','#7be4ad'),('independent_travel','#ffd071')]:
   X,Z=info[key];d.ellipse((ox+(X-x0)*sc-5,oz+(Z-z0)*sc-5,ox+(X-x0)*sc+5,oz+(Z-z0)*sc+5),fill=col)
  d.text((20,650),'Cyan = mapped footprint • red = conflicting OSM node • green/yellow = independent reference points',font=font(16),fill='white')
 rows=np.arange(v.shape[0])>=max(0,g-y0)
 def elev(axis,reverse):
  w=np.flip(v,axis=axis) if reverse else v;i=np.argmax(w>0,axis=axis);m=np.max(w>0,axis=axis)
  ar=np.take_along_axis(w,np.expand_dims(i,axis),axis=axis).squeeze(axis);return p[np.where(m,ar,0)[rows]][::-1]
 for i,(arr,label) in enumerate([(elev(1,False),'NORTH'),(elev(1,True),'SOUTH'),(elev(2,False),'WEST'),(elev(2,True),'EAST')]):
  x=20+440*i;y=740;panel(arr,(x,y),label,min(420/arr.shape[1],250/arr.shape[0]))
 im.save(path)
def run(base,out,src):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 d=json.loads(src.read_text());features={(v['type'],v['id']):v for v in d['features']}
 z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial');info={}
 palace=features['way',332256074];geom=sourcegeom(palace,one);node=features['node',1159488139];point=sourcegeom(node,one)
 assert geom.area>900 and geom.area<1200
 wiki=Point(project(one,-10.913001,-37.049384));travel=Point(project(one,-10.912966,-37.049236));assert geom.buffer(2).covers(wiki) and geom.buffer(2).covers(travel)
 assert geom.distance(point)>20
 for k,b in BOUNDS.items():
  g={'palacio':-1575,'salvador':-1573,'catedral':-1574}[k];v,n,e=extract(world,b);x0,x1,z0,z1,y0,y1=b
  i={'name':LABELS[k],'bounds':b,'origin':[y0,z0,x0],'ground_y':g,'shape':list(v.shape),'entity_tags':dict(collections.Counter(t for j in e for t in j['tags']).most_common(40))}
  if k=='palacio':
   i.update(mapped_outline=list(geom.exterior.coords),mapped_osm_way=332256074,conflicting_node=[point.x,point.y],independent_wikimedia=[wiki.x,wiki.y],independent_travel=[travel.x,travel.y],area_m2=geom.area,old_point_distance_m=geom.distance(point),old_model_audit_bounds=[5884,5928,-10995,-10974])
  elif k=='salvador':
   i['osm_node']=list(sourcegeom(features['node',2068429105],one).coords)[0];i['independent_travel']=project(one,-10.911578,-37.049106);i['inferred_saved_shell']=[5930,5943,-11201,-11166]
  else:
   i['mapped_outline']=list(sourcegeom(features['way',308501409],one).exterior.coords)
  info[k]=i;np.savez_compressed(out/(k+'.npz'),v=v,names=np.array(n));(out/(k+'_entities.json')).write_text(json.dumps(e,ensure_ascii=False));render(out/(k+'_audit.png'),k,i,v,n,e)
  print(k,json.dumps(i,ensure_ascii=False),flush=True)
 (out/'audit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2));(out/'projection.json').write_text(json.dumps(one))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
