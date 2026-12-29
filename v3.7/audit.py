"""Audit protected historic sites against public cartography and the actual v3.6 archive."""
from pathlib import Path
import sys,json,math,zipfile,collections,subprocess,hashlib
import numpy as np
from shapely import Polygon, Point, LineString, contains_xy
from shapely.ops import polygonize,unary_union
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/('v3.6' if (P.parent/'v3.6').exists() else 'v36')))
from planner import Saved,project,sourcegeom,normal,shell,sha,PREFIX
from nbt import *
BASE_SHA='2ae3b5e5f06c1381bd0a077d0263205a2f2d5c06fc3179651848bd627f669562'
IDS={'catedral':('way',308501409),'palacio':('node',1159488139),'museu':('relation',12006554),'salvador':('node',2068429105),'alfandega':('way',365709069),'fausto':('node',10062724505)}
LABELS={'catedral':'Catedral Metropolitana','palacio':'Palácio Olímpio Campos','museu':'Museu da Gente Sergipana','salvador':'Igreja de São Salvador','alfandega':'Centro Cultural de Aracaju','fausto':'Praça Fausto Cardoso'}
BBOX='(-10.9199,-37.0558,-10.9088,-37.0460)'
RETAIN={'building','building:levels','height','roof:shape','roof:height','leisure','place','historic','tourism','amenity','name','type','natural','surface','highway','area','access'}
def fetch(out):
 q=f'[out:json][timeout:90];(way["building"]{BBOX};relation["building"]{BBOX};nwr["name"~"Fausto Cardoso|Almirante Barroso|Olímpio Campos|Olimpio Campos|São Salvador|Catedral Metropolitana|Museu da Gente|Centro Cultural de Aracaju|General Valadão",i]{BBOX};way["leisure"="park"]{BBOX};way["place"="square"]{BBOX};way["highway"="pedestrian"]{BBOX};);out geom;'
 for url in ('https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'):
  try:
   subprocess.run(['curl','-fLsS','--max-time','110','-A','Aracaju-Minecraft-Historic/3.7','-G','--data-urlencode','data='+q,url,'-o',str(out/'raw.json')],check=True)
   d=json.loads((out/'raw.json').read_text());assert not d.get('remark')
   records=[]
   for a in d['elements']:
    t={k:v for k,v in a.get('tags',{}).items() if k in RETAIN}
    if not any(k in t for k in ('historic','tourism','place','amenity','leisure','building')):continue
    # Keep only public named landmarks and squares; no residential identifying information.
    if 'name' in t and not any(s in normal(t['name']) for s in ('fausto cardoso','almirante barroso','olimpio campos','sao salvador','catedral metropolitana','museu da gente','centro cultural de aracaju','general valadao')):t.pop('name')
    r={'type':a['type'],'id':a['id'],'tags':t}
    if a['type']=='node':r.update(lat=a['lat'],lon=a['lon'])
    elif a['type']=='way':r['coords']=[[v['lon'],v['lat']] for v in a.get('geometry',[])]
    else:r['members']=[{'role':m.get('role',''),'coords':[[g['lon'],g['lat']] for g in m.get('geometry',[])]} for m in a.get('members',[]) if m.get('type')=='way' and m.get('geometry')]
    records.append(r)
   d={'provenance':{'source':url,'osm_timestamp':d['osm3s']['timestamp_osm_base'],'query_bbox':BBOX,'attribution':'© OpenStreetMap contributors; ODbL 1.0; https://www.openstreetmap.org/copyright'},'features':records}
   (out/'historic_source.json').write_text(json.dumps(d,ensure_ascii=False));return d
  except Exception as e:print('Source attempt',url,str(e),flush=True)
 raise RuntimeError('No valid historic source')
def colors(b):
 if b in AIR:return (21,34,41)
 for name,c in [('light_gray',(177,176,168)),('white',(240,236,221)),('yellow',(222,188,85)),('orange',(208,140,68)),('red',(171,83,56)),('light_blue',(123,175,196)),('blue',(93,137,176)),('cyan',(77,154,164)),('green',(94,133,81)),('brown',(133,92,65)),('gray',(95,99,103)),('black',(46,47,51))]:
  if b.startswith(name+'_'):return c
 if 'glass' in b:return (136,189,207)
 if 'sandstone' in b:return (218,199,151)
 if 'quartz' in b:return (236,232,218)
 if 'calcite' in b:return (226,225,212)
 if 'terracotta' in b:return (174,104,75)
 if 'brick' in b:return (156,90,75)
 if 'planks' in b or 'log' in b:return (143,102,64)
 if 'leaves' in b or 'grass' in b:return (83,133,73)
 if 'water' in b:return (60,131,166)
 if 'stone' in b:return (166,162,154)
 return (157,150,137)
def extract(world,bounds):
 x0,x1,z0,z1,y0,y1=bounds;names=['air'];lookup={'air':0};v=np.zeros((y1-y0,z1-z0,x1-x0),np.uint16);entities=[]
 for cx in range(x0//16,(x1-1)//16+1):
  for cz in range(z0//16,(z1-1)//16+1):
   try:ch=world.chunk(cx,cz)
   except ValueError:continue
   xs=max(x0,cx*16);xe=min(x1,cx*16+16);zs=max(z0,cz*16);ze=min(z1,cz*16+16)
   for sy in range(y0//16,(y1-1)//16+1):
    if sy not in ch.sections:continue
    sec=ch.sections[sy];table=[]
    for n in sec.names:
     if n in AIR:n='air'
     if n not in lookup:lookup[n]=len(names);names.append(n)
     table.append(lookup[n])
    ys=max(y0,sy*16);ye=min(y1,sy*16+16)
    a=sec.decode()[ys-sy*16:ye-sy*16,zs-cz*16:ze-cz*16,xs-cx*16:xe-cx*16]
    v[ys-y0:ye-y0,zs-z0:ze-z0,xs-x0:xe-x0]=np.array(table)[a]
   raw=read_region_chunk(world.region(cx,cz,'entities'),cx,cz)
   if raw:
    _,d=Reader(raw).root()
    for e in listv(d,'Entities'):
     p=listv(e,'Pos')
     if not len(p)==3 or not (x0-2<=p[0]<x1+2 and z0-2<=p[2]<z1+2 and y0-2<=p[1]<y1+2):continue
     typ=get(e,'id','');tr=get(e,'transformation',{})
     r={'id':typ,'pos':p,'tags':listv(e,'Tags'),'transformation':{'translation':listv(tr,'translation'),'scale':listv(tr,'scale'),'left_rotation':listv(tr,'left_rotation'),'right_rotation':listv(tr,'right_rotation')}}
     if typ=='minecraft:block_display':r['block']=get(get(e,'block_state',{}),'Name','').split(':')[-1]
     if typ=='minecraft:item_display':r['item_model']=get(get(get(e,'item',{}),'components',{}),'minecraft:item_model','')
     if typ=='minecraft:text_display':r['text']=get(e,'text','')
     entities.append(r)
 return v,names,entities
def audit_image(path,k,info,v,names,entities):
 y0,z0,x0=info['origin'];g=info['ground_y'];p=np.array([colors(b) for b in names],np.uint8)
 heights=np.max(np.where(v>0,np.arange(v.shape[0])[:,None,None],-1),axis=0)
 zs,xs=np.indices(heights.shape)
 top=v[np.maximum(heights,0),zs,xs]
 a=p[top];H,W=top.shape;scale=int(max(2,min(6,460/max(H,W))))
 im=Image.new('RGB',(1500,1000),'#13282b');d=ImageDraw.Draw(im)
 f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',28);sm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
 d.text((24,16),LABELS[k]+' | v3.6 saved geometry audit',font=f,fill='white')
 d.text((24,56),f'North up • X east / Z south • origin ({x0}, {z0}) • ground Y {g} • block-only views',font=sm,fill='#c0d8d8')
 def panel(arr,xy,lab,s=None):
  ar=Image.fromarray(np.uint8(arr));sc=s or min(460/ar.width,390/ar.height);ar=ar.resize((max(1,int(ar.width*sc)),max(1,int(ar.height*sc))),Image.Resampling.NEAREST);im.paste(ar,xy);d.text((xy[0],xy[1]-24),lab,font=sm,fill='white')
 panel(a,(20,110),'Roof and top surfaces')
 fl=p[v[max(0,min(v.shape[0]-1,g+1-y0))]];panel(fl,(510,110),f'Floor slice Y={g+1}')
 # Mark old display anchors in orthographic map separately.
 b=a.copy()
 for e in entities:
  X=int(math.floor(e['pos'][0]))-x0;Z=int(math.floor(e['pos'][2]))-z0
  if 0<=X<W and 0<=Z<H:b[Z,X]=[242,206,93]
 panel(b,(1000,110),'Existing display anchors (gold)')
 # Four actual elevations height cropped at the physical roof.
 rows=np.arange(v.shape[0])>=max(0,g-y0)
 def elev(axis,reverse):
  w=np.flip(v,axis=axis) if reverse else v;i=np.argmax(w>0,axis=axis);m=np.max(w>0,axis=axis)
  ar=np.take_along_axis(w,np.expand_dims(i,axis),axis=axis).squeeze(axis);ar=np.where(m,ar,0);return p[ar[rows]][::-1]
 panels=[(elev(1,False),'NORTH, looking south'),(elev(1,True),'SOUTH, looking north'),(elev(2,False),'WEST, looking east'),(elev(2,True),'EAST, looking west')]
 for i,(arr,label) in enumerate(panels):
  x=24+(i%2)*740;y=560+(i//2)*210;panel(arr,(x,y),label,min(700/arr.shape[1],175/arr.shape[0]))
 im.save(path)
def main(base,out):
 assert sha(base)==BASE_SHA;out.mkdir(parents=True,exist_ok=True)
 d=fetch(out);z=zipfile.ZipFile(base);one=json.loads(z.read(PREFIX+'arnis_one_world.json'));world=Saved(z,out/'partial')
 prior=json.loads(z.read('osm_public_buildings.json'))
 feats={(a['type'],a['id']):a for a in d['features']}
 for a in prior['features']:
  if (a['type'],a['id']) in IDS.values():feats.setdefault((a['type'],a['id']),a)
 polys=[]
 for a in feats.values():
  g=sourcegeom(a,one)
  if g is not None and g.geom_type in ('Polygon','MultiPolygon') and g.area>12:polys.append((a,g))
 info={}
 for k,id in IDS.items():
  a=feats[id];geom=sourcegeom(a,one);point=geom.representative_point()
  cand=[]
  if geom.geom_type=='Point':
   for b,g in polys:
    if k=='fausto':
     if ('fausto cardoso' in normal(b['tags'].get('name','')) or b['tags'].get('leisure')=='park' or b['tags'].get('place')=='square') and g.distance(point)<20:cand.append((g.distance(point),not g.covers(point),-g.area,b,g))
    elif b['tags'].get('building') and g.distance(point)<25 and g.area>35:cand.append((g.distance(point),not g.covers(point),g.area,b,g))
   cand.sort(key=lambda i:i[:3])
   print('CANDIDATES',k,[(round(v[0],1),v[3]['id'],v[3]['tags'],round(v[4].area,1),[round(i,1) for i in v[4].bounds]) for v in cand[:6]],flush=True)
   if cand and cand[0][0]<3:
    _,_,_,a,geom=cand[0]
   else:
    # Preserve uncertainty: this is an audit bounds only, not a fictional footprint.
    geom=point.buffer(34 if k=='fausto' else 24,quad_segs=1)
  bx0,bz0,bx1,bz1=geom.bounds
  pad=7 if k!='fausto' else 4;x0,x1=math.floor(bx0-pad),math.ceil(bx1+pad);z0,z1=math.floor(bz0-pad),math.ceil(bz1+pad)
  # Large square audit bounded, centered on the genuine named monument.
  if x1-x0>190 or z1-z0>190:
   x0,x1=max(x0,math.floor(point.x-92)),min(x1,math.ceil(point.x+92));z0,z1=max(z0,math.floor(point.y-92)),min(z1,math.ceil(point.y+92))
  zsam=np.linspace(z0,z1-1,15,dtype=int);xsam=np.linspace(x0,x1-1,15,dtype=int)
  ground=[h for x in xsam for zz in zsam for h,b,ok in [world.surface(int(x),int(zz))] if ok and -1605<h<-1530 and b in ('grass_block','dirt','smooth_stone','light_gray_concrete','gray_concrete','stone_bricks','polished_andesite','stone','sand','sandstone','gravel','cobblestone','bricks','gray_terracotta','light_gray_concrete_powder')]
  g=int(collections.Counter(ground).most_common(1)[0][0]) if ground else -1578
  top=[world.roof_top(int(x),int(zz))[0] for x in xsam for zz in zsam];y0=g-2;y1=min(g+85,max([g+10]+[h+3 for h in top if g<=h<=g+80]))
  if k=='catedral':y1=max(y1,g+45)
  v,names,ents=extract(world,(x0,x1,z0,z1,y0,y1))
  poly=geom.__geo_interface__
  data={'name':LABELS[k],'osm_id':a['id'],'osm_type':a['type'],'tags':a['tags'],'geometry':poly,'point':[point.x,point.y],'origin':[y0,z0,x0],'bounds':[x0,x1,z0,z1,y0,y1],'ground_y':g,'shape':list(v.shape),'entities':len(ents),'entity_tags':dict(collections.Counter(t for e in ents for t in e['tags']).most_common(20)),'materials':dict(collections.Counter({names[int(j)]:int(c) for j,c in zip(*np.unique(v,return_counts=True))}).most_common(20)),'candidate_footprints':[{'id':i[3]['id'],'tags':i[3]['tags'],'distance':round(i[0],3),'geometry':i[4].__geo_interface__} for i in cand[:8]],'actual_footprint':a['type']!='node'}
  info[k]=data
  np.savez_compressed(out/(k+'.npz'),v=v,names=np.array(names))
  (out/(k+'_entities.json')).write_text(json.dumps(ents,ensure_ascii=False))
  audit_image(out/(k+'_audit.png'),k,data,v,names,ents)
  print('AUDIT',k,json.dumps({j:data[j] for j in ('osm_id','ground_y','bounds','entities','entity_tags','materials','actual_footprint')},ensure_ascii=False),flush=True)
 (out/'audit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
