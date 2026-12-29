"""Match openly tagged buildings against the actual saved geometry.
OSM tags are evidence, not surveyed truth. Do not invent missing dimensions.
Only sufficiently matched, non-protected shells receive material changes.
"""
from pathlib import Path
import sys,zipfile,math,json,re,csv,collections,shutil,hashlib
import numpy as np
from shapely import Polygon,contains_xy
from PIL import ImageColor
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v2.4'))
from nbt import *
from prepare import PREFIX
class Survey(World):
 def __init__(self,src,built=None):
  super().__init__(src.parent);self.src=src;self.built=built;self.hm={}
 def region(self,x,z,kind='region'):
  n=f'r.{x//32}.{z//32}.mca'
  if self.built and (self.built/n).exists():return self.built/n
  return self.src/n
 def surf(self,x,z):
  k=x//16,z//16
  try:
   c=self.chunk(*k)
   if k not in self.hm:
    raw=get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE')
    self.hm[k]=unpack_longs(raw,12,256).reshape(16,16)+int(get(c.d,'yPos',-127))*16-1
   y=int(self.hm[k][z%16,x%16]);b=c.get(x,y,z)
   if b in AIR:y,b=c.top(x,z)
   return y,b
  except (ValueError,FileNotFoundError,TypeError):return -9999,'air'
 def safeget(self,x,y,z):
  try:return self.get(x,y,z)
  except (ValueError,FileNotFoundError):return 'air'
 def reset(self):
  self.chunks.clear();self.hm.clear()
def roof(b):
 return (b.endswith('_concrete') or b.endswith('_terracotta') or b.endswith('_wool') or b.endswith('_slab') or b.endswith('_stairs') or b.endswith('_planks') or 'glass' in b or b in {'terracotta','smooth_stone','stone_bricks','bricks','mud_bricks','smooth_sandstone','quartz_block','smooth_quartz','calcite','iron_block','deepslate_tiles','polished_andesite'})
def shell(b):return (b.endswith('_concrete') or b.endswith('_terracotta') or b=='terracotta') and 'glazed_' not in b
def fullroof(b):return shell(b) or b.endswith('_wool') or b in {'smooth_stone','stone_bricks','bricks','mud_bricks','smooth_sandstone','quartz_block','smooth_quartz','calcite','iron_block','deepslate_tiles','polished_andesite'}
def floor(b):return fullroof(b) or b.endswith('_planks')
def metric(v):
 if not v:return None
 m=re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*(?:m|metres?|meters?)?\s*',str(v).lower())
 if not m:return None
 f=float(m.group(1).replace(',','.'))
 return f if 0<f<300 else None
DYES={'white':(225,224,216),'light_gray':(157,157,151),'gray':(68,73,75),'black':(34,37,42),'brown':(116,78,50),'red':(164,51,48),'orange':(208,122,41),'yellow':(228,184,39),'lime':(112,164,45),'green':(78,100,48),'cyan':(38,123,136),'light_blue':(73,154,199),'blue':(58,74,158),'purple':(125,57,156),'magenta':(177,77,181),'pink':(215,137,162)}
CLAY={'white':(210,179,161),'light_gray':(140,113,102),'gray':(76,60,55),'black':(52,37,30),'brown':(77,51,36),'red':(147,66,50),'orange':(161,84,38),'yellow':(183,133,41),'lime':(104,118,55),'green':(76,83,42),'cyan':(86,91,91),'light_blue':(116,109,137),'blue':(75,58,87),'purple':(118,70,89),'magenta':(150,88,108),'pink':(160,77,80)}
MATERIAL={'brick':'bricks','bricks':'bricks','roof_tiles':'terracotta','tiles':'terracotta','tile':'terracotta','concrete':'light_gray_concrete','plaster':'white_concrete','cement':'light_gray_concrete','stone':'stone_bricks','metal':'smooth_stone','steel':'gray_concrete','slate':'deepslate_tiles','asphalt':'gray_concrete','wood':'spruce_planks'}
def mapped(tags,prefix):
 mat=tags.get(prefix+':material','').lower().strip();col=tags.get(prefix+':colour','').lower().strip()
 if col:
  col=col.replace('grey','gray')
  try:c=ImageColor.getrgb(col)
  except ValueError:
   c=DYES.get(col.replace(' ','_'))
  if c and len(c)==3:
   # Clay tile roofs use the closest clay dye; other painted surfaces use concrete.
   palette=CLAY if mat in {'roof_tiles','tiles','tile','clay','brick','bricks','terracotta'} else DYES
   dye=min(palette,key=lambda k:sum((a-b)**2 for a,b in zip(c,palette[k])))
   return dye+('_terracotta' if palette is CLAY else '_concrete')
 return MATERIAL.get(mat)
def project(meta,one,lat,lon):
 lat0=one['origin_lat'];lon0=one['origin_lon']
 r=6371000*math.cos(math.radians(lat0))*one['scale']
 merc=lambda a:math.log(math.tan(math.pi/4+math.radians(a)/2))
 return r*math.radians(lon-lon0),-r*(merc(lat)-merc(lat0))
def points(poly,step=1,cap=80):
 x0,z0,x1,z1=poly.bounds
 x=np.arange(math.floor(x0),math.ceil(x1),step);z=np.arange(math.floor(z0),math.ceil(z1),step)
 if len(x)*len(z)>500000:return []
 xx,zz=np.meshgrid(x,z);mask=contains_xy(poly,xx+.5,zz+.5)
 p=np.column_stack((xx[mask],zz[mask]))
 if len(p)>cap:p=p[np.linspace(0,len(p)-1,cap,dtype=int)]
 return [tuple(map(int,v)) for v in p]
def percentile(a,q):return float(np.percentile(a,q))
def storeys(w,x,z,g,h):
 n=0
 for y in range(int(g)+1,int(h)-1):
  if floor(w.safeget(x,y,z)) and w.safeget(x,y+1,z) in AIR and w.safeget(x,y+2,z) in AIR:
   if any(roof(w.safeget(x,y+k,z)) for k in range(3,8)):n+=1
 return n
def main(base,work,data):
 work=Path(work);d=json.loads(Path(data).read_text());src=work/'source';built=work/'built';out=work/'geographic';out.mkdir(exist_ok=True)
 with zipfile.ZipFile(base) as z:
  meta=json.loads(z.read(PREFIX+'metadata.json'));one=json.loads(z.read(PREFIX+'arnis_one_world.json'))
 assert meta['projection']=='web_mercator' and abs(one['scale']-1)<1e-8
 for a in one['areas']:
  x,z=project(meta,one,a['max_lat'],a['min_lon']);assert abs(x-a['min_x'])<1.1 and abs(z-a['min_z'])<1.1,(a,x,z)
 prot={tuple(map(int,l.split())) for l in (work/'protected_chunks.txt').read_text().splitlines() if l.strip()}
 groups=collections.defaultdict(list);report=[];count=collections.Counter()
 for item in d['buildings']:
  try:
   poly=Polygon([project(meta,one,lat,lon) for lon,lat in item['coordinates']])
   if not poly.is_valid or poly.area<9 or poly.area>60000:count['invalid_or_small']+=1;continue
   x,z=poly.centroid.coords[0];groups[math.floor(x/512),math.floor(z/512)].append((item,poly))
  except Exception:count['invalid_or_small']+=1
 changes=collections.defaultdict(dict);changed_buildings=set();samples=[];marked=set()
 baseworld=Survey(src);editworld=Survey(src,built)
 # Each matched source polygon is audited independently; no changes made
 # merely because an OSM reference exists. Maps can disagree or be obsolete.
 for ri,(region,items) in enumerate(sorted(groups.items())):
  baseworld.reset();editworld.reset()
  for item,poly in items:
   tags=item['tags'];bid=item['id'];count['audited']+=1
   core=poly.buffer(-.8)
   p=points(core if not core.is_empty else poly,cap=60)
   ring=points(poly.buffer(4).difference(poly.buffer(1.0)),cap=65)
   x,z=poly.centroid.coords[0]
   row={'osm_way_id':bid,'x':round(x,2),'z':round(z,2),'footprint_area_m2':round(poly.area,1),'height_tag_m':metric(tags.get('height')),'levels_tag':metric(tags.get('building:levels')),'roof_shape':tags.get('roof:shape'),'roof_material':tags.get('roof:material'),'roof_colour':tags.get('roof:colour'),'wall_material':tags.get('building:material'),'wall_colour':tags.get('building:colour'),'match':'unmatched','roof_edits':0,'facade_edits':0}
   if len(p)<4 or len(ring)<5:row['match']='insufficient_samples';report.append(row);continue
   # Robust outside ground estimate, using the lower side of the near ring.
   s=[(a,b,*baseworld.surf(a,b)) for a,b in p];rs=[baseworld.surf(a,b) for a,b in ring]
   gy=[yy for yy,block in rs if -1610<yy<-1450 and 'leaves' not in block and not block.endswith('_log') and block not in AIR|{'water','lava'}]
   if len(gy)<6:row['match']='no_ground_reference';report.append(row);continue
   g=percentile(gy,25);low=[yy for yy in gy if abs(yy-g)<=2]
   if len(low)<5:row['match']='unstable_ground_reference';report.append(row);continue
   g=float(np.median(low))
   high=[(a,b,yy,n) for a,b,yy,n in s if roof(n) and yy>=g+3 and yy<g+250]
   fraction=len(high)/len(p);row['roof_match_fraction']=round(fraction,3)
   if fraction<.80:row['match']='footprint_mismatch';report.append(row);continue
   heights=[v[2] for v in high];h=percentile(heights,90)
   if percentile(heights,90)-percentile(heights,10)>max(8,(h-g)*.25):
    row['match']='mixed_roof_heights';report.append(row);continue
   # Near exterior ring must provide corroborating unobstructed ground.
   exterior=sum(yy<=g+2 for yy in gy)/len(gy)
   row['ground_reference_m']=round(g,2);row['observed_height_m']=round(h-g,2);row['outside_ground_fraction']=round(exterior,3)
   row['match']='high_confidence' if fraction>=.90 and exterior>=.35 else 'probable'
   count[row['match']]+=1
   if row['height_tag_m'] is not None:
    row['height_error_m']=round((h-g)-row['height_tag_m'],2);count['explicit_height_compared']+=1
    if abs(row['height_error_m'])<=2:count['height_within_2m']+=1
   if row['levels_tag'] is not None:
    vv=[storeys(baseworld,a,b,g,yy) for a,b,yy,n in high[::max(1,len(high)//5)][:5]]
    if vv:
     row['floor_count_estimate']=round(float(np.median(vv)));count['levels_compared']+=1
     if row['floor_count_estimate']==row['levels_tag']:count['levels_agreement']+=1
   # Existing hand-built sites, every entity-bearing chunk, all prior traffic
   # chunks and a boundary halo are protected, including Aruanã and Ícone.
   x0,z0,x1,z1=poly.bounds
   if any((cx,cz) in prot for cx in range(math.floor((x0-1)/16),math.floor((x1+1)/16)+1) for cz in range(math.floor((z0-1)/16),math.floor((z1+1)/16)+1)):
    row['material_status']='protected';count['protected_matches']+=1;report.append(row);continue
   rmat=mapped(tags,'roof');fmat=mapped(tags,'building')
   if row['match']!='high_confidence' or (not rmat and not fmat):report.append(row);continue
   # Keep one-block buffer from vector outline. Restrict roof to actual roof
   # cells, don't repaint parapets, terraces, existing roof accessories, stairs.
   cells=points(poly,cap=100000)
   if len(cells)<8 or len(cells)>30000:report.append(row);continue
   allset=set(cells);interior=set(points(poly.buffer(-.6),cap=100000))
   def edit(a,yy,b,new,kind):
    if (a//16,b//16) in prot:return
    old=editworld.safeget(a,yy,b)
    if old==new or not fullroof(old):return
    key=(a//16,b//16);idx=(a,yy,b)
    if idx in marked:return
    marked.add(idx);changes[key][idx]=(old,new,bid,kind)
    row[kind+'_edits']+=1
    if len(samples)<25 and (not any(s['kind']==kind for s in samples) or len(samples)<8):samples.append({'pos':[a,yy,b],'block':new,'before':old,'kind':'source_'+kind,'osm_way_id':bid})
   if rmat:
    for a,b in interior:
     yy,n=baseworld.surf(a,b)
     if fullroof(n) and yy>=g+3 and abs(yy-h)<=max(4,(h-g)*.12):
      # Never erase customized full-block glass/skylights or roof utilities.
      edit(a,yy,b,rmat,'roof')
   if fmat:
    walls=[]
    for a,b in cells:
     yy,n=baseworld.surf(a,b)
     if not roof(n) or yy<g+3:continue
     for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
      if (a+dx,b+dz) in allset or (a-dx,b-dz) not in allset:continue
      ot,_=baseworld.surf(a+dx,b+dz);it,_=baseworld.surf(a-dx,b-dz)
      if ot>=yy-3 or it<yy-2:continue
      for y in range(max(int(g)+1,ot+1),min(yy,int(g)+180)):
       old=editworld.safeget(a,y,b)
       if not shell(old) or editworld.safeget(a+dx,y,b+dz) not in AIR:continue
       if editworld.safeget(a-dx,y,b-dz) not in AIR:continue
       walls.append((a,y,b,old))
    # Preserve contrasting original decorative bands and accent colors.
    if walls:
     freq=collections.Counter(v[3] for v in walls);dominant,m=freq.most_common(1)[0]
     if m>=len(walls)*.55:
      for a,y,b,n in walls:
       if n==dominant:edit(a,y,b,fmat,'facade')
   if row['roof_edits'] or row['facade_edits']:changed_buildings.add(bid)
   report.append(row)
  if (ri+1)%25==0:print('GEOGRAPHY',ri+1,'/',len(groups),'audited',count['audited'],'matched',count['high_confidence']+count['probable'],flush=True)
 # Apply to copy of generic citywide result. Preserve exact heightmaps and
 # all unchanged chunk streams, compare actual final states and originals.
 byreg=collections.defaultdict(dict)
 for (cx,cz),es in changes.items():byreg[cx//32,cz//32][cx,cz]=es
 edited=collections.Counter()
 for (rx,rz),chunks in sorted(byreg.items()):
  name=f'r.{rx}.{rz}.mca';p=(built/name if (built/name).exists() else src/name);dst=out/name;up={}
  for (cx,cz),es in chunks.items():
   raw=read_region_chunk(p,cx,cz);c=Chunk(raw);orig=Reader(raw).root()[1]['Heightmaps']
   for (x,y,z),(old,new,bid,kind) in es.items():
    assert c.get(x,y,z)==old and fullroof(old),(x,y,z,old,c.get(x,y,z))
    c.set(x,y,z,new);edited[kind]+=1
   data=c.save();rn,rd=Reader(data).root();rd['Heightmaps']=orig;up[cx%32+32*(cz%32)]=encode(rn,rd)
  rewrite_region(p,up,dst)
  for i in range(1024):
   cx,cz=rx*32+i%32,rz*32+i//32
   after=read_region_chunk(dst,cx,cz)
   if i not in up:assert after==read_region_chunk(p,cx,cz)
   else:
    assert after==up[i]
    a=Chunk(read_region_chunk(p,cx,cz));b=Chunk(after)
    for (x,y,z),(old,new,_,_) in chunks[cx,cz].items():assert a.get(x,y,z)==old and b.get(x,y,z)==new
    # Compare every changed palette cell; positively account for all edits.
    for sy,sec in a.sections.items():
     if sy not in b.sections:raise AssertionError('section removed')
     oth=b.sections[sy]
     aa=np.asarray(sec.names,dtype=object)[sec.decode()];bb=np.asarray(oth.names,dtype=object)[oth.decode()]
     for yy,zz,xx in np.argwhere(aa!=bb):
      assert (cx*16+int(xx),sy*16+int(yy),cz*16+int(zz)) in chunks[cx,cz]
    assert set(a.sections)==set(b.sections)
  assert len(chunks)>0
 # TSV contains measurements and tags, not private personal information.
 keys=['osm_way_id','x','z','footprint_area_m2','match','roof_match_fraction','outside_ground_fraction','ground_reference_m','observed_height_m','height_tag_m','height_error_m','levels_tag','floor_count_estimate','roof_shape','roof_colour','roof_material','wall_colour','wall_material','material_status','roof_edits','facade_edits']
 with (work/'geographic_building_audit.csv').open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=keys);writer.writeheader();writer.writerows(report)
 result={'source':d['provenance'],'projection_verified_against_all_saved_area_bounds':True,'tag_counts':dict(count),'material_edits':dict(edited),'source_matched_buildings_refinished':len(changed_buildings),'changed_regions':len(byreg),'changed_chunks':sum(len(v) for v in byreg.values()),'samples':samples,'height_geometry_changes':0,'audit_only_height_disagreements':True,'all_other_chunks_verified_unchanged':True}
 (work/'geodata_validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print('GEODATA VERIFIED',json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
