"""Public-use matching and conservative, non-destructive civic detailing."""
import sys,math,json,collections,zipfile,hashlib,importlib.util,unicodedata,re
from pathlib import Path
import numpy as np
from shapely import Polygon,Point,LineString,STRtree,contains_xy
from shapely.ops import polygonize,unary_union
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('residential34',P.parent/('v3.4' if (P.parent/'v3.4').exists() else 'v34')/'planner.py')
res=importlib.util.module_from_spec(s);s.loader.exec_module(res)
from nbt import *
from models import models
old=res.old
Terrain,Saved,project,ROAD,PAVE,GRAY,GARDEN,SITE,PLAIN,PREFIX,sha,write,face,rotate,quaternion_y,route_points,cell,shell,roof,volumes=[getattr(res,k) for k in ('Terrain','Saved','project','ROAD','PAVE','GRAY','GARDEN','SITE','PLAIN','PREFIX','sha','write','face','rotate','quaternion_y','route_points','cell','shell','roof','volumes')]
BASE_SHA='c9941d86cbde2d3b7589128606348c217b193b0e763a34b553662f06bd426e4c'
OUT='Aracaju_Public_Landmarks_v3.6.0.zip'
GEO=models()
# Restrict extra private-place changes: existing landmarks and residential sites remain protected.
PROTECT=('aruana eco praia','icone','pitu com pirao','ilha dos namorados','mercado municipal antonio franco','mercado antonio franco')
REFERENCE={
 'catedral':{'aliases':['catedral metropolitana','catedral nossa senhora da conceicao','catedral de aracaju'],'name':'Catedral Metropolitana','style':'gothic','reference':'catedral'},
 'palacio':{'aliases':['palacio olimpio campos','palacio museu olimpio campos','palacio-museu olimpio campos'],'name':'Palácio Olímpio Campos','style':'classical','reference':'palacio'},
 'museu':{'aliases':['museu da gente sergipana','atheneuzinho'],'name':'Museu da Gente Sergipana','style':'eclectic','reference':'museu'},
 'alfandega':{'aliases':['centro cultural de aracaju','antiga alfandega','centro cultural aracaju'],'name':'Centro Cultural de Aracaju','style':'classical_arch','reference':'alfandega'},
 'salvador':{'aliases':['igreja sao salvador','capela de sao salvador','capela sao salvador'],'name':'Igreja São Salvador','style':'historic_church','reference':'salvador'},
 'teatro':{'aliases':['teatro tobias barreto'],'name':'Teatro Tobias Barreto','style':'modern','reference':'teatro'},
 'jardins':{'aliases':['shopping jardins','jardins shopping'],'name':'Shopping Jardins','style':'modern','reference':'jardins'},
 'riomar':{'aliases':['riomar shopping','shopping riomar','rio mar shopping','shopping rio mar'],'name':'RioMar Shopping','style':'modern','reference':'riomar'},
}
SUB={'worship':'PATRIMÔNIO RELIGIOSO','education':'EDUCAÇÃO','museum':'CULTURA E MEMÓRIA','theatre':'CULTURA E ARTES','library':'BIBLIOTECA','government':'SERVIÇO PÚBLICO','health':'SAÚDE','mall':'CENTRO COMERCIAL','retail':'COMÉRCIO LOCAL','market':'MERCADO','office':'SERVIÇOS','food':'GASTRONOMIA','transport':'TRANSPORTE','hotel':'HOSPEDAGEM','plaza':'ESPAÇO PÚBLICO','monument':'MEMÓRIA E PATRIMÔNIO'}
FURN={'worship':('church_pew','altar'),'education':('school_desk_pair','classroom_board'),'museum':('museum_case','ceramic_exhibit'),'theatre':('theatre_seats','reception_desk'),'library':('library_bookcase','school_desk_pair'),'government':('reception_desk','public_office_desk'),'health':('reception_desk','clinic_couch'),'mall':('retail_clothes_rack','retail_shelf'),'retail':('retail_shelf','reception_desk'),'market':('retail_shelf','reception_desk'),'office':('public_office_desk','library_bookcase'),'hotel':('reception_desk',),'transport':('reception_desk','theatre_seats')}
def normal(s):return re.sub(r'[^a-z0-9]+',' ',''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c))).strip()
def name(t):return t.get('name') or t.get('official_name') or ''
def ref(t):
 n=normal(' '.join(t.get(k,'') for k in ('name','official_name','alt_name')))
 for k,r in REFERENCE.items():
  if any(normal(a) in n for a in r['aliases']):return k
 return None
def cat(t):
 b=t.get('building:use',t.get('building',''));a=t.get('amenity','');s=t.get('shop','');tour=t.get('tourism','');hist=t.get('historic','')
 if a=='place_of_worship' or b in ('church','cathedral','chapel','temple','mosque','synagogue','religious'):return 'worship'
 if tour in ('museum','gallery') or a=='museum' or b=='museum':return 'museum'
 if a in ('theatre','cinema','arts_centre') or b in ('theatre','theater'):return 'theatre'
 if a=='library' or b=='library':return 'library'
 if a in ('school','kindergarten','university','college') or b in ('school','kindergarten','university','college') or t.get('office')=='educational_institution':return 'education'
 if a in ('hospital','clinic','doctors','dentist','pharmacy','veterinary') or b in ('hospital','clinic'):return 'health'
 if s in ('mall','department_store'):return 'mall'
 if a=='marketplace' or b=='marketplace':return 'market'
 if a in ('townhall','courthouse','community_centre','post_office','police','fire_station','public_building','social_facility') or b in ('public','civic','government') or t.get('office') in ('government','administrative'):return 'government'
 if a in ('restaurant','cafe','fast_food') or b=='restaurant':return 'food'
 if tour=='hotel' or b=='hotel':return 'hotel'
 if a in ('bus_station','ferry_terminal') or b in ('transportation','train_station'):return 'transport'
 if a=='bank' or b=='office' or t.get('office'):return 'office'
 if s and s not in ('no','vacant','closed') or b in ('retail','commercial','supermarket'):return 'retail'
 if t.get('place')=='square':return 'plaza'
 if hist in ('monument','memorial','wayside_shrine') or tour=='artwork':return 'monument'
 if hist in ('building','castle') and name(t):return 'museum'
 return None
def sourcegeom(a,one):
 def coords(ls):return [project(one,lat,lon) for lon,lat in ls]
 if a['type']=='node':return Point(project(one,a['lat'],a['lon']))
 if a['type']=='way':
  p=coords(a.get('coords',[]))
  if len(p)<2:return None
  if len(p)>3 and np.allclose(p[0],p[-1]):
   q=Polygon(p);return q if q.is_valid else None
  return LineString(p)
 outer=[];inner=[]
 for m in a.get('members',[]):
  cs=coords(m.get('coords',[]))
  if len(cs)>1:(inner if m['role']=='inner' else outer).append(LineString(cs))
 if not outer:return None
 polys=list(polygonize(unary_union(outer)))
 if not polys:return None
 poly=unary_union(polys)
 if inner:
  ps=list(polygonize(unary_union(inner)))
  if ps:poly=poly.difference(unary_union(ps))
 return poly if poly.is_valid and not poly.is_empty else None
def sample(poly,cap=40):
 if poly.is_empty:return []
 x0,z0,x1,z1=poly.bounds
 # Ring and large-complex sampling without a full city-size mesh.
 step=max(1,int(math.sqrt(max(1,(x1-x0)*(z1-z0))/120000)))
 x=np.arange(math.floor(x0),math.ceil(x1),step);z=np.arange(math.floor(z0),math.ceil(z1),step)
 xx,zz=np.meshgrid(x,z);mask=contains_xy(poly,xx+.5,zz+.5);pp=np.column_stack((xx[mask],zz[mask]))
 if len(pp)>cap:pp=pp[np.linspace(0,len(pp)-1,cap,dtype=int)]
 return [tuple(map(int,v)) for v in pp]
def style_for(t,c,r):
 if r:return REFERENCE[r]['style']
 s=t.get('building:architecture','').lower()
 if 'gothic' in s:return 'gothic'
 if 'classic' in s or 'baroque' in s:return 'classical'
 if c=='worship':return 'religious'
 if c=='museum' and t.get('historic'):return 'eclectic'
 return 'modern' if c in ('mall','retail','health','office','education','transport','theatre','food','hotel','market') else 'classical'
def named_display(t,c,r):return (REFERENCE[r]['name'] if r else name(t))[:100]
def feature_match(src,poly,features,tree):
 t=src['tags'];best=None
 # Exact building tags outweigh contextual POI, but an explicitly named contained point may supply its name.
 cc=cat(t);sr=ref(t)
 if cc not in (None,'plaza','monument'):best=(45 if cc!='retail' else 25,src,cc,'explicit_building_use')
 if sr:best=(1000,src,cc or 'museum','named_building_reference')
 for ii in tree.query(poly,predicate='intersects'):
  a,g,c=features[int(ii)];tt=a['tags'];r=ref(tt)
  if c in ('plaza','monument'):continue
  if g.geom_type=='Point':
   if not poly.buffer(.15).covers(g):continue
   score=(41 if cc and cc!='retail' and c!=cc else 55)+(15 if name(tt) else 0)+(800 if r else 0)
   ev='mapped_public_poi_inside_outline'
  elif g.area>0:
   overlap=poly.intersection(g).area
   if overlap<.80*poly.area or overlap<.76*g.area:continue
   score=80+(12 if name(tt) else 0)+(800 if r else 0)
   ev='mapped_public_polygon_matches_outline'
  else:continue
  if cc=='mall' and c!='mall' and not r:score=10
  if best is None or score>best[0]:best=(score,a,c,ev)
 if best is None:return None
 _,a,c,ev=best;at=a['tags']
 # Retain geometry and explicit architecture of footprint; matching public feature provides use/name.
 out={**src,'tags':{**t,**at},'matched_feature':{'type':a['type'],'id':a['id']},'category':c}
 return out,c,ev
class Plan(res.Plan):
 def __init__(self,base,work):
  assert sha(base)==BASE_SHA
  self.z=zipfile.ZipFile(base);self.work=work;self.one=json.loads(self.z.read(PREFIX+'arnis_one_world.json'));assert abs(self.one['scale']-1)<1e-8
  self.src=json.loads((work/'osm_public_buildings.json').read_text());self.world=Saved(self.z,work/'partial')
  self.protected={tuple(map(int,l.split())) for l in (P.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
  self.traffic,self.walk=route_points(self.z);self.roads=old.Roads(json.loads(self.z.read('osm_streets.json')),self.one)
  self.records=[];self.occupied=set();self.count=collections.Counter();self.reject=collections.Counter();self.districts=collections.Counter();self.good=set();self.plazas=set();self.sign_names=set()
  self.refstatus={k:{'name':r['name'],'source_matches':0,'candidate_buildings':0,'enhanced_buildings':0,'models':[],'reason_counts':collections.Counter()} for k,r in REFERENCE.items()}
  self.features=[]
  for a in self.src['features']:
   r=ref(a['tags'])
   if r:self.refstatus[r]['source_matches']+=1
   c=cat(a['tags'])
   if not c:continue
   g=sourcegeom(a,self.one)
   if g is not None and not g.is_empty:self.features.append((a,g,c))
  self.tree=STRtree([g for a,g,c in self.features])
 def matched(self,poly):
  core=sample(poly.buffer(-.55),36);outer=sample(poly.buffer(5).difference(poly.buffer(1.0)),48)
  if len(core)<5:return None
  vals=[self.world.roof_top(x,z) for x,z in outer];low=[h for h,b in vals if -1610<h<-1450 and b in (SITE|ROAD|GRAY)]
  if len(low)<5:return None
  g=int(np.median(low));hs=[self.world.roof_top(x,z) for x,z in core];highs=[h for h,b in hs if roof(b) and g+3<=h<=g+180]
  if len(highs)<.70*len(core):return None
  return g,int(np.median(highs)),round(len(highs)/len(core),3)
 def arrival(self,p,y):
  for dist in (3,5,8,11,15,20):
   for dx,dz in ((1,0),(0,1),(-1,0),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
    x,z=cell(np.array(p)+np.array([dx,dz])*dist);h,b,f=self.world.surface(x,z)
    if f and b in SITE and not self.locked(x,z) and self.traffic.query([x+.5,z+.5])[0]>3.5 and self.get(x,h+1,z) in PLAIN and self.get(x,h+2,z) in PLAIN:return [x+.5,h+1,z+.5]
  return None
 def add_public(self,src,c,ev,model,p,yaw,support,detail,ground=False):
  # Dedicated nameplate texture generated after verified placement; geometry is identical.
  r=ref(src['tags']);label=named_display(src['tags'],c,r)
  kind='interior_'+model if detail=='interior' else 'public_wayfinding' if detail=='wayfinding' else 'named_facade' if model=='named_plaque' else 'facade_'+model.split('_')[0]
  if self.add(src,kind,model,p,yaw,support,ev+'_'+detail,ground,district=c):
   q=self.records[-1];q.update(category=c,public_name=label,reference_key=r,detail_type=detail,matched_feature=src.get('matched_feature',{'type':src['type'],'id':src['id']}),source_evidence=ev,architectural_style=style_for(src['tags'],c,r))
   if model.startswith('named_'):
    q['sign_label']=label;q['sign_subtitle']=SUB[c]
    if 'arrival' not in q:
     a=self.arrival([p[0],p[2]],p[1])
     if a:q['arrival']=a
   if r:self.refstatus[r]['models'].append(model)
   return True
  return False
 def facade(self,src,poly,c,ev,g,h,r):
  style=style_for(src['tags'],c,r);label=named_display(src['tags'],c,r);color='ivory' if style in ('gothic','historic_church','eclectic') else 'limestone'
  ring=poly.buffer(.70).difference(poly.buffer(-1.35));wallcells=sample(ring,140 if r else 84);inner=poly.buffer(-.30);outer=poly.buffer(.30);edges=[]
  for x,z in wallcells:
   if self.locked(x,z):continue
   for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
    if outer.covers(Point(x+.5+dx,z+.5+dz)) or not outer.covers(Point(x+.5,z+.5)) or not inner.covers(Point(x+.5-dx,z+.5-dz)):continue
    q=np.array([x+.5+dx*.535,z+.5+dz*.535]);d=self.roads.nearest(q)[0]
    edges.append((d,x,z,dx,dz,q))
  edges.sort(key=lambda i:i[0]);edges=edges[:80 if r else 48]
  before=len(self.records);n_sign=0;n_orn=0;n_arch=0;n_corn=0;n_ped=0
  for _,x,z,dx,dz,q in edges:
   f=face([dx,dz]);tx,tz=-dz,dx
   def wall(u,v):return (x+u*tx,v,z+u*tz)
   def solid(ls):return all(shell(self.get(*p)) for p in ls)
   # Existing three-wide opaque support; never attach over a window/door.
   if label and not n_sign and (normal(label),c) not in self.sign_names:
    for yy in (g+3,g+4,g+2,g+5,g+6):
     if yy>=h:continue
     sup=[wall(j,yy) for j in (-1,0,1)]
     if solid(sup) and self.add_public(src,c,ev,'named_plaque',[q[0],yy+.5,q[1]],f,sup,'named_wall_identity'):
      self.sign_names.add((normal(label),c));n_sign=1;break
   # Two vertical blocks of real glazing with support on side(s), original trim only.
   if style in ('gothic','classical_arch','eclectic','historic_church','religious') and n_arch<(5 if r else 2):
    for yy in range(g+2,min(h-1,g+15)):
     if 'glass' not in self.get(x,yy,z) or 'glass' not in self.get(x,yy+1,z):continue
     sup=[wall(0,yy),wall(0,yy+1)]+[wall(j,yy) for j in (-1,1) if shell(self.get(*wall(j,yy)))]
     if len(sup)<3:continue
     m=('ogival_' if style=='gothic' else 'round_arch_')+color
     if self.add_public(src,c,ev,m,[q[0],yy+1,q[1]],f,sup,'existing_tall_glass_opening_reference_trim' if r else 'existing_tall_glass_opening_inferred_trim'):n_arch+=1;break
   # Original pilasters placed on real solid masonry strips, no artificial windows.
   if style!='modern' and n_orn<(6 if r else 2):
    for yy in (g+1,g+5,g+9) if r else (g+1,g+4):
     if yy+2>=h:continue
     sup=[wall(0,yy+j) for j in range(3)]
     if solid(sup) and self.add_public(src,c,ev,'pilaster_'+color,[q[0],yy,q[1]],f,sup,'opaque_wall_reference_relief' if r else 'opaque_wall_inferred_relief'):n_orn+=1;break
   if n_corn<(4 if r else 1):
    for yy in (g+4,g+6,h-1,g+3):
     if not g+2<=yy<=h:continue
     sup=[wall(j,yy) for j in (-1,0,1)]
     if solid(sup) and self.add_public(src,c,ev,'modern_fascia' if style=='modern' else 'cornice_'+color,[q[0],yy+.25,q[1]],f,sup,'existing_wall_band_reference' if r else 'existing_wall_band_inferred'):n_corn+=1;break
   if r and style=='classical' and not n_ped:
    for yy in (g+5,g+7,h-2):
     if yy<=g+2 or yy+1>h:continue
     sup=[wall(j,yy+k) for j in (-1,0,1) for k in (0,1)]
     if solid(sup) and self.add_public(src,c,ev,'classical_pediment',[q[0],yy,q[1]],f,sup,'classical_ornament_reference_relief'):n_ped=1;break
   if n_sign and n_corn>=(4 if r else 1) and (style=='modern' or n_orn>=(6 if r else 2)) and (style not in ('gothic','classical_arch','eclectic','historic_church','religious') or n_arch>=2):break
  return len(self.records)-before
 def interior(self,src,poly,c,ev,g,h,r):
  if c not in FURN:return
  core=poly.buffer(-1.85)
  if core.is_empty:return
  points=sample(core,72 if r else 30)
  # Near a wall instead of the center of walking routes, then deterministic distribution.
  points.sort(key=lambda p:(abs(poly.boundary.distance(Point(p[0]+.5,p[1]+.5))-3),p[0],p[1]))
  before=len(self.records);maxn=(6 if r else 3 if poly.area>180 else 1);placed=0
  for x,z in points:
   if self.locked(x,z):continue
   p=np.array([x+.5,z+.5])
   # Require existing roof and floor, not merely an empty mapped outline.
   top,bb=self.world.roof_top(x,z)
   if not roof(bb) or top<g+4:continue
   for fy in range(g,g+5):
    if not shell(self.get(x,fy,z)) or self.get(x,fy+1,z) not in PLAIN or self.get(x,fy+2,z) not in PLAIN:continue
    # Saved enclosure: actual wall/glazing in two orthogonal directions, not an outdoor roof.
    if not all(any(shell(self.get(x+dx*j,fy+2,z+dz*j)) or 'glass' in self.get(x+dx*j,fy+2,z+dz*j) for j in range(2,15)) for dx,dz in ((1,0),(0,1))):continue
    # A full two-block approach route to the furniture must be clear beside it.
    for f in (0,90,180,270):
     m=FURN[c][placed%len(FURN[c])];pos=[p[0],fy+1,p[1]]
     cells=volumes(m,pos,f);foot={(a,b) for a,_,b in cells}
     if any(not core.buffer(.65).covers(Point(a+.5,b+.5)) for a,b in foot):continue
     sup=[(a,fy,b) for a,b in foot]
     if not all(shell(self.get(*v)) for v in sup):continue
     front=rotate((0,-2),f);ax,az=cell(p+front)
     if not core.covers(Point(ax+.5,az+.5)) or any(self.get(ax,fy+j,az) not in PLAIN for j in (1,2)):continue
     if any(self.get(a,yy,b) not in PLAIN for a,yy,b in cells):continue
     if self.add_public(src,c,ev,m,pos,f,sup,'interior'):placed+=1;break
    else:continue
    break
   if placed>=maxn:break
 def building(self,src,poly,c,ev):
  t=src['tags'];r=ref(t);label=name(t)
  if r:self.refstatus[r]['candidate_buildings']+=1
  if any(k in normal(label) for k in PROTECT) or self.locked(*map(math.floor,poly.representative_point().coords[0])):
   self.reject['protected_landmark']+=1
   if r:self.refstatus[r]['reason_counts']['protected_landmark']+=1
   return
  m=self.matched(poly)
  if m is None:
   self.reject['roof_ground_mismatch']+=1
   if r:self.refstatus[r]['reason_counts']['roof_ground_mismatch']+=1
   return
  g,h,ratio=m;self.count['matched_buildings']+=1
  before=len(self.records);self.facade(src,poly,c,ev,g,h,r);self.interior(src,poly,c,ev,g,h,r)
  if len(self.records)>before:
   self.good.add(src['id'])
   for q in self.records[before:]:q.update(match_roof_fraction=ratio,matched_height_m=h-g,source_area_m2=round(poly.area,1))
   if r:self.refstatus[r]['enhanced_buildings']+=1
  else:
   self.reject['matched_but_no_clear_site']+=1
   if r:self.refstatus[r]['reason_counts']['matched_but_no_clear_site']+=1
 def buildings(self):
  candidates=[]
  for a in self.src['buildings']:
   g=sourcegeom(a,self.one)
   if g is None or not 19<=g.area<=160000:continue
   m=feature_match(a,g,self.features,self.tree)
   if not m:continue
   src,c,ev=m;candidates.append((src,g,c,ev))
  # Named references first; then highest-evidence public building matches.
  candidates.sort(key=lambda v:(ref(v[0]['tags']) is None,not bool(name(v[0]['tags'])),v[3]!='mapped_public_polygon_matches_outline',v[0]['id']))
  self.count['candidate_buildings']=len(candidates);print('CANDIDATES',len(candidates),collections.Counter(x[2] for x in candidates),flush=True)
  for i,(src,g,c,ev) in enumerate(candidates):
   self.building(src,g,c,ev)
   if i%150==0:print('PUBLIC BUILDINGS',i,'enhanced',len(self.good),'models',len(self.records),flush=True)
 def places(self):
  for a,g,c in self.features:
   t=a['tags'];label=name(t)
   if c not in ('plaza','monument') or not label or (normal(label),c) in self.sign_names:continue
   if any(k in normal(label) for k in PROTECT):continue
   center=g.representative_point().coords[0]
   # Wayfinding, not a fictional monument: a modest interpretative marker near the mapped place, clear of foot/vehicle routes.
   sites=[]
   if c=='plaza' and g.area>0:sites=sample(g.buffer(-2),40)
   else:
    for rad in (3,5,7,9):
     sites.extend(cell(np.array(center)+np.array([math.cos(j*math.pi/4),math.sin(j*math.pi/4)])*rad) for j in range(8))
   for x,z in sites:
    if self.locked(x,z):continue
    p=np.array([x+.5,z+.5]);h,b,f=self.world.surface(x,z)
    if not f or b not in SITE:continue
    yaw=face(np.asarray(center)-p) if np.linalg.norm(np.asarray(center)-p)>1 else 0
    cells=volumes('named_wayfinding',[p[0],h+1,p[1]],yaw);foot={(a,b) for a,_,b in cells}
    if any(self.world.surface(a,b)[0]!=h or self.world.surface(a,b)[1] not in SITE for a,b in foot):continue
    if self.add_public(a,c,'mapped_public_place','named_wayfinding',[p[0],h+1,p[1]],yaw,[(a,h,b) for a,b in foot],'wayfinding',True):
     self.sign_names.add((normal(label),c));self.plazas.add((a['type'],a['id']));break
 def run(self):
  self.buildings();self.places()
  assert len(self.good)>70 and len(self.records)>150,(len(self.good),len(self.records),self.count,self.reject)
  for v in self.refstatus.values():v['models']=dict(collections.Counter(v['models']));v['reason_counts']=dict(v['reason_counts'])
  report={'provenance':self.src['provenance'],'counts':dict(self.count),'rejections':dict(self.reject),'enhanced_building_ways':len(self.good),'enhanced_public_spaces':len(self.plazas),'categories':dict(collections.Counter(r['category'] for r in self.records)),'reference_landmarks':self.refstatus,'scope':'Only source-matched public sites with verified existing walls, floors and clearance. Not an exhaustive survey or full structural rebuild.'}
  write(self.work/'planning_report.json',report);write(self.work/'public_placements.json',self.records);print('PUBLIC PLANNING COMPLETE',json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':Plan(Path(sys.argv[1]),Path(sys.argv[2])).run()
