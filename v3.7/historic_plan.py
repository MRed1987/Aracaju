"""Coordinate-specific historic architecture, using actual saved geometry, not placement on POI alone."""
import math,json,collections,itertools
from pathlib import Path
import numpy as np
P=Path(__file__).parent
AIR={'air','cave_air','void_air','light'}
STRUCT=('concrete','terracotta','quartz','diorite','stone','sandstone','brick','glass','door','trapdoor','andesite','granite','planks','iron_bars','calcite')
COL={'cream':'smooth_sandstone','ivory':'smooth_quartz','white':'white_concrete','stone':'polished_diorite','shade':'light_gray_concrete','dark':'dark_oak_planks','bronze':'waxed_weathered_copper','gold':'gold_block','blue':'blue_stained_glass','glass':'light_blue_stained_glass','amber':'yellow_stained_glass','red':'red_terracotta','marble':'quartz_block','gray':'gray_concrete','black':'black_concrete','green':'green_terracotta','wood':'spruce_planks','linen':'white_wool','burgundy':'red_wool','slate':'deepslate_tiles','leaf':'azalea_leaves','ochre':'yellow_terracotta'}
# Explicit saved-model bounds; source polygon remains recorded separately.
# Palace has a documented earlier v1.2 model ~65m east of a contradictory OSM node;
# do not modify any other building at the node.
BOUNDS={'catedral':(5631,5679,-10986,-10962),'museu':(6091,6123,-10534,-10498),'alfandega':(6017,6050,-11466,-11426),'salvador':(5930,5943,-11201,-11166)}
def cub(a,b,c,d,e,f,material):return ([round(a,4),round(b,4),round(c,4)],[round(d,4),round(e,4),round(f,4)],material)
def grid(lo,hi):return itertools.product(*(range(math.floor(x+1e-5),math.ceil(y-1e-5)) for x,y in zip(lo,hi)))
def overlap(a,b):
 return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.018 for i in range(3))
def quat(q):
 if len(q)!=4:return np.eye(3)
 x,y,z,w=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def entity_box(e):
 p=np.array(e['pos']);t=e['transformation']
 if e['id']=='minecraft:block_display' and len(t['scale'])==3:
  q=np.array(t['scale']);r=quat(t['left_rotation'])@np.diag(q)@quat(t['right_rotation']);a=np.array(list(itertools.product((0.,1.),repeat=3)))@r.T+p+np.array(t['translation'] or [0,0,0]);return (a.min(0).tolist(),a.max(0).tolist())
 if e['id']=='minecraft:item_display':return ((p-np.array([1.5, .3,1.5])).tolist(),(p+np.array([1.5,3.3,1.5])).tolist())
 if e['id']=='minecraft:text_display':return ((p-.5).tolist(),(p+1.).tolist())
 return None
def structural(s):return any(v in s for v in STRUCT) and not any(v in s for v in ('powder','carpet','wall_banner'))
def facade_polyline(points,width,dep,col):
 parts=[]
 for a,b in zip(points,points[1:]):
  steps=max(1,math.ceil(math.dist(a,b)/.13))
  for j in range(steps+1):
   t=j/steps;x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
   parts.append(cub(x-width/2,y-width/2,0,x+width/2,y+width/2,dep,col))
 return parts
def arch(u,y,w,h,style='pointed',col='ivory',depth=.18,bar=.13,base=True):
 # y is sill; preserve actual glazing behind the molding.
 a=w/2;r=h*(.36 if style=='pointed' else .32);j=y+h-r;b=bar/2
 parts=[cub(u-a-b,y,0,u-a+b,j,depth,col),cub(u+a-b,y,0,u+a+b,j,depth,col)]
 if style=='pointed':
  for sign in (-1,1):
   pts=[(u+sign*a*(1-t),j+r*(1-(1-t)**1.35)) for t in np.linspace(0,1,13)]
   parts+=facade_polyline(pts,bar,depth,col)
 else:parts+=facade_polyline([(u+a*math.cos(t),j+r*math.sin(t)) for t in np.linspace(0,math.pi,19)],bar,depth,col)
 if base:parts.append(cub(u-a-.12,y-.10,0,u+a+.12,y+.015,depth+.07,col))
 return parts
def ring(u,y,r,col='ivory',dep=.19,spokes=8):
 # Rose window / oculus, polygonal original tracery, transparent center.
 pts=[(u+r*math.cos(t),y+r*math.sin(t)) for t in np.linspace(0,2*math.pi,33)]
 parts=facade_polyline(pts,.16,dep,col)
 for i in range(spokes):
  a=i*math.tau/spokes
  parts+=facade_polyline([(u+.13*math.cos(a),y+.13*math.sin(a)),(u+(r-.12)*math.cos(a),y+(r-.12)*math.sin(a))],.075,dep-.03,col)
 parts.append(cub(u-.15,y-.15,0,u+.15,y+.15,dep+.025,'gold' if col=='cream' else col));return parts
def rose_medallion(u,y,r,col='ivory'):
 m=[]
 for j in np.linspace(-r+.09,r-.09,int(r*15)+1):
  a=math.sqrt(max(0,(r-.07)**2-j*j))
  if a>.08:m.append(cub(u-a,y+j-.06,0,u+a,y+j+.06,.045,'blue'))
 m+=ring(u,y,r,col,.20,8)
 for j in range(8):
  a=j*math.tau/8
  m+=ring(u+r*.55*math.cos(a),y+r*.55*math.sin(a),r*.19,col,.14,0)
 return m
def tracery(u,y,w,h,col='ivory'):
 m=arch(u,y,w,h,'pointed',col,.20,.14)
 for v in (u-w*.22,u,u+w*.22):m.append(cub(v-.041,y+.08,.008,v+.041,y+h*.68,.10,col))
 for j in (y+h*.27,y+h*.50):m.append(cub(u-w*.46,j,.008,u+w*.46,j+.075,.09,col))
 return m
def rooftop_gable():
 # Shaped pediment above the generic flat roof; it is a visual decorative volume.
 m=[cub(-2.0,0,-.55,2.0,.22,.55,'ivory')]
 for i in range(18):
  w=1.88*(1-i/18);y=.22+i*.21;m.append(cub(-w,y,-.44,w,y+.22,.44,'cream'))
 for side in (-1,1):
  pts=[(-1.92,.26),(0,4.0),(1.92,.26)]
  for a,b,c in facade_polyline(pts,.16,.12,'ivory'):m.append(cub(a[0],a[1],side*.48-.06,b[0],b[1],side*.48+.06,c))
  for a,b,c in rose_medallion(0,1.43,.57,'ivory'):m.append(cub(a[0],a[1],side*.48-.07,b[0],b[1],side*.48+.07,c))
 m.extend([cub(-.06,4.0,-.06,.06,4.67,.06,'gold'),cub(-.26,4.38,-.06,.26,4.48,.06,'gold')])
 return m
def pilaster(u,y,h,col='ivory',w=.5):
 m=[cub(u-w*.7,y,0,u+w*.7,y+.14,.26,col),cub(u-w*.55,y+.14,0,u+w*.55,y+.30,.20,col),cub(u-w*.35,y+.30,0,u+w*.35,y+h-.38,.12,col)]
 for dx in [-.22,0,.22]:m.append(cub(u+dx*w-.022,y+.36,.12,u+dx*w+.022,y+h-.44,.165,'white'))
 m += [cub(u-w*.54,y+h-.38,0,u+w*.54,y+h-.25,.23,col),cub(u-w*.72,y+h-.25,0,u+w*.72,y+h-.09,.30,col),cub(u-w*.60,y+h-.09,0,u+w*.60,y+h,.21,col)]
 return m
def cornice(u,y,w,col='ivory'):
 m=[cub(u-w/2,y,0,u+w/2,y+.10,.12,col),cub(u-w/2,y+.10,0,u+w/2,y+.23,.24,col),cub(u-w/2,y+.23,0,u+w/2,y+.31,.34,col)]
 for a in np.arange(u-w/2+.24,u+w/2-.15,.42):m.append(cub(a-.075,y-.115,0,a+.075,y,.18,col))
 return m
def railing(u,y,w,col='ivory'):
 m=[cub(u-w/2,y,0,u+w/2,y+.13,.34,col),cub(u-w/2,y+.69,0,u+w/2,y+.81,.36,col)]
 for a in np.arange(u-w/2+.12,u+w/2-.08,.27):
  m.extend([cub(a-.052,y+.13,.12,a+.052,y+.26,.25,col),cub(a-.037,y+.26,.14,a+.037,y+.56,.23,col),cub(a-.057,y+.56,.12,a+.057,y+.69,.26,col)])
 return m
def pediment(u,y,w,h,col='ivory'):
 m=[cub(u-w/2,y,0,u+w/2,y+.13,.26,col)]
 m+=facade_polyline([(u-w/2,y+.20),(u,y+h),(u+w/2,y+.20)],.18,.27,col)
 m+=facade_polyline([(u-w*.40,y+.28),(u,y+h-.19),(u+w*.40,y+.28)],.075,.18,col)
 return m
class Site:
 def __init__(self,k,info,v,names,ents,bounds):
  self.k=k;self.info=info;self.v=v;self.names=names;self.y0,self.z0,self.x0=info['origin'];self.g=info['ground_y'];self.bounds=bounds;self.ents=ents;self.old=[b for e in ents if (b:=entity_box(e))];self.records=[];self.new=[];self.rej=collections.Counter()
  self.oldcells=collections.defaultdict(list);self.newcells=collections.defaultdict(list)
  for b in self.old:
   for c in grid(*b):self.oldcells[c].append(b)
 def get(self,x,y,z):
  a,b,c=y-self.y0,z-self.z0,x-self.x0
  if 0<=a<self.v.shape[0] and 0<=b<self.v.shape[1] and 0<=c<self.v.shape[2]:return str(self.names[self.v[a,b,c]])
  return 'outside'
 def valid(self,b):
  x0,x1,z0,z1=self.bounds
  if b[0][0]<x0-2 or b[1][0]>x1+2 or b[0][2]<z0-2 or b[1][2]>z1+2:return False
  for c in grid(b[0],b[1]):
   if self.get(*c) not in AIR:return False
   if any(overlap(b,q) for q in self.oldcells[c]) or any(overlap(b,q) for q in self.newcells[c]):return False
  return True
 def ray(self,side,u,y):
  x0,x1,z0,z1=self.bounds;t=math.floor(u);yy=math.floor(y)
  if side in 'EW':
   if not z0<=t<z1:return None
   for x in (range(x1-1,x0-1,-1) if side=='E' else range(x0,x1)):
    s=self.get(x,yy,t)
    if structural(s):return (x+1 if side=='E' else x,(x,yy,t,s))
  else:
   if not x0<=t<x1:return None
   for z in (range(z1-1,z0-1,-1) if side=='S' else range(z0,z1)):
    s=self.get(t,yy,z)
    if structural(s):return (z+1 if side=='S' else z,(t,yy,z,s))
  return None
 def face(self,side,u,y,kind,parts,ratio=.83,offset=.025,plane=None):
  # Choose the outer plane from the actual local wall, avoiding a hidden relief.
  hits=[self.ray(side,(a[0]+b[0])/2,(a[1]+b[1])/2) for a,b,_ in parts]
  if plane is None:
   ds=[h[0] for h in hits if h]
   if not ds:self.rej['no_wall']+=1;return False
   # Majority backing; protruding details reject individual affected parts.
   plane=collections.Counter(ds).most_common(1)[0][0]
  fac=1 if side in 'ES' else -1
  o=plane+fac*offset;out=[];support=set()
  for (a,b,col),h in zip(parts,hits):
   # Mirror into world using outward depth, u preserved in map coordinate.
   if side in 'EW':d=cub(min(o+fac*a[2],o+fac*b[2]),a[1],a[0],max(o+fac*a[2],o+fac*b[2]),b[1],b[0],col)
   else:d=cub(a[0],a[1],min(o+fac*a[2],o+fac*b[2]),b[0],b[1],max(o+fac*a[2],o+fac*b[2]),col)
   if self.valid(d):
    out.append(d)
    if h and abs(h[0]-plane)<=1:support.add(h[1])
  if len(out)<math.ceil(ratio*len(parts)) or not support:self.rej['facade_fit']+=1;return False
  return self.add(kind,out,support,side)
 def add(self,kind,parts,support,side='interior'):
  if not parts or not support:return False
  a=np.min([b[0] for b in parts],0);b=np.max([b[1] for b in parts],0);pos=[round(float(t),4) for t in (a+b)/2]
  assert all(b-a<23.9)
  air=set(c for q in parts for c in grid(q[0],q[1]));r={'site':self.k,'kind':kind,'side':side,'pos':pos,'parts':parts,'support_cells':sorted(support),'air_cells':[(*c,self.get(*c)) for c in sorted(air)],'id':f'{self.k}_{len(self.records):04d}'}
  self.records.append(r)
  for q in parts:
   for c in grid(q[0],q[1]):self.newcells[c].append(q)
  return True
 def windows(self,side,yrange,style,col,kind):
  x0,x1,z0,z1=self.bounds;start,end=(z0,z1) if side in 'EW' else (x0,x1)
  for y1,y2 in yrange:
   mask=[]
   for u in range(start,end):
    hs=[self.ray(side,u+.5,y+.5) for y in range(y1,y2)]
    mask.append(sum(h is not None and 'glass' in h[1][3] for h in hs)>=max(1,(y2-y1)//2))
   ranges=[];a=None
   for i,yes in enumerate(mask+[False]):
    if yes and a is None:a=i
    if not yes and a is not None:ranges.append((start+a,start+i));a=None
   for a,b in ranges:
    if b-a>4 or a==start or b==end:continue
    u=(a+b)/2;w=(b-a)+.10;h=y2-y1+.45
    self.face(side,u,y1,kind,arch(u,y1-.05,w,h,style,col),.85)
 def band(self,side,y,start,end,col,kind):
  for u in np.arange(start+1.25,end-1.,2.55):self.face(side,u,y,kind,cornice(u,y,2.38,col),.85)
 def cladding(self,side,yrange,kind,col):
  x0,x1,z0,z1=self.bounds;start,end=(z0,z1) if side in 'EW' else (x0,x1)
  materials={'pink_terracotta','terracotta','white_terracotta','yellow_terracotta','red_terracotta'}
  if self.k=='alfandega':materials={'pink_terracotta'}
  nominal={'E':x1,'W':x0,'S':z1,'N':z0}[side]
  fac=1 if side in 'ES' else -1
  for u0 in range(start,end,4):
   for y0 in range(yrange[0],yrange[1],3):
    parts=[];supports=set()
    for u in range(u0,min(end,u0+4)):
     for y in range(y0,min(yrange[1],y0+3)):
      h=self.ray(side,u+.5,y+.5)
      if not h or h[1][3] not in materials or abs(h[0]-nominal)>3:continue
      # Inset joints and pale stone only on existing coloured masonry, never windows/doors.
      a=h[0]+fac*.004;b=h[0]+fac*.020
      q=cub(min(a,b),y+.012,u+.012,max(a,b),y+.988,u+.988,col) if side in 'EW' else cub(u+.012,y+.012,min(a,b),u+.988,y+.988,max(a,b),col)
      if self.valid(q):parts.append(q);supports.add(h[1])
    if parts:self.add(kind,parts,supports,side)
 def floor(self,kind,x,y,z,parts,rot=0):
  out=[]
  for a,b,col in parts:
   if rot%180==90:a,b=([a[2],a[1],a[0]],[b[2],b[1],b[0]])
   out.append(cub(x+a[0],y+a[1],z+a[2],x+b[0],y+b[1],z+b[2],col))
  if not all(self.valid(q) for q in out):self.rej['floor_fit']+=1;return False
  # Only floor-supported models; keep pedestrian aisles, entrances, stairs and other details clear.
  ground=min(q[0][1] for q in out);support=set()
  for q in out:
   if q[0][1]>ground+.05:continue
   for X,Z in itertools.product(range(math.floor(q[0][0]+1e-5),math.ceil(q[1][0]-1e-5)),range(math.floor(q[0][2]+1e-5),math.ceil(q[1][2]-1e-5))):
    Y=math.floor(ground-.01);s=self.get(X,Y,Z)
    if not structural(s) and s not in ('grass_block','dirt'):self.rej['floor_support']+=1;return False
    support.add((X,Y,Z,s))
  return self.add(kind,out,support)
def pew():
 m=[cub(-.93,.44,-.31,.93,.53,.29,'wood'),cub(-.93,.68,.24,.93,.97,.32,'dark'),cub(-.96,.97,.22,.96,1.02,.34,'wood')]
 for a in (-.86,.86):m.extend([cub(a-.05,0,-.25,a+.05,.98,.30,'dark'),cub(a-.065,0,-.56,a+.065,.37,-.48,'dark')])
 m.append(cub(-.92,.34,-.6,.92,.41,-.45,'wood'));return m
def altar():
 return [cub(-1.05,0,-.55,1.05,.12,.55,'marble'),cub(-.85,.12,-.38,.85,.85,.38,'stone'),cub(-1.12,.85,-.55,1.12,.97,.55,'ivory'),cub(-1,.97,-.5,1,1.01,.5,'linen'),cub(-.045,1.01,-.05,.045,1.82,.05,'gold'),cub(-.33,1.53,-.05,.33,1.62,.05,'gold')]+[cub(x-.025,1.01,-.04,x+.025,1.42,.04,'linen') for x in (-.80,-.60,.60,.80)]
def case(i=0):
 m=[cub(-.66,0,-.39,.66,.72,.39,'dark'),cub(-.70,.72,-.43,.70,.79,.43,'marble'),cub(-.70,1.47,-.43,.70,1.53,.43,'bronze')]
 for x,z in itertools.product((-.64,.64),(-.37,.37)):m.append(cub(x-.018,.79,z-.018,x+.018,1.47,z+.018,'bronze'))
 # Original ceramic vessel or small model boat, no reproductions of museum artwork.
 if i%2:
  for j in range(7):
   w=.13+.022*min(j,6-j);m.append(cub(-w,.79+j*.079,-w,w,.87+j*.079,w,'ochre'))
 else:
  m.extend([cub(-.35,.8,-.13,.35,.92,.13,'wood'),cub(-.02,.92,-.02,.02,1.37,.02,'dark'),cub(.01,1.03,-.015,.32,1.36,.015,'linen')])
 return m
def bookcase():
 m=[cub(-.95,0,-.28,.95,.08,.28,'dark'),cub(-.95,1.82,-.28,.95,1.92,.28,'wood')]
 for x in (-.95,.85):m.append(cub(x,0,-.28,x+.10,1.92,.28,'dark'))
 for i,y in enumerate((.20,.61,1.03,1.45)):
  m.append(cub(-.89,y,-.28,.89,y+.065,.28,'wood'))
  for j in range(13):
   x=-.82+j*.125;m.append(cub(x,y+.065,-.20,x+.10,y+.30+(j%3)*.035,.18,['blue','burgundy','ochre','linen','green'][j%5]))
 return m
def bench():
 m=[cub(-.99,.43,-.29,.99,.51,.29,'wood'),cub(-.99,.72,.24,.99,.98,.31,'wood')]
 for x in (-.79,.79):m.extend([cub(x-.07,0,-.24,x+.07,.45,.24,'gray'),cub(x-.05,.45,.23,x+.05,1.01,.32,'gray')])
 return m
def planter():
 m=[cub(-.43,0,-.43,.43,.12,.43,'stone'),cub(-.39,.12,-.39,.39,.61,.39,'cream'),cub(-.47,.60,-.47,.47,.70,.47,'ivory'),cub(-.37,.69,-.37,.37,.79,.37,'dark')]
 for x,z,w,h in [(-.19,-.1,.19,.3),(.22,.06,.17,.37),(0,.2,.20,.27),(0,-.22,.19,.40)]:m.append(cub(x-w,.76,z-w,x+w,.76+h,z+w,'leaf'))
 return m
def lamp():
 m=[cub(-.28,0,-.28,.28,.14,.28,'gray'),cub(-.16,.14,-.16,.16,.30,.16,'gray'),cub(-.065,.30,-.065,.065,2.55,.065,'gray'),cub(-.23,2.54,-.23,.23,2.63,.23,'gray'),cub(-.17,2.63,-.17,.17,3.02,.17,'amber'),cub(-.26,3.02,-.26,.26,3.10,.26,'gray'),cub(-.10,3.10,-.10,.10,3.23,.10,'gray')]
 for x,z in itertools.product((-.18,.18),repeat=2):m.append(cub(x-.027,2.63,z-.027,x+.027,3.03,z+.027,'gray'))
 return m
def tower(xw=3.0,h=6.8):
 # Slim high bell tower of São Salvador; ornamental volume on verified roof, not walkable.
 w=xw/2;m=[cub(-w,0,-w,w,.22,w,'ivory'),cub(-w*.86,.22,-w*.86,w*.86,3.35,w*.86,'cream')]
 for x,z in itertools.product((-w*.77,w*.77),repeat=2):m.append(cub(x-.14,.22,z-.14,x+.14,3.34,z+.14,'ivory'))
 for side in ('N','S','E','W'):
  # Dark narrow belfry with cream pointed surround. Solid architectural silhouette.
  a=arch(0,1.52,1.20,1.58,'pointed','ivory',.09,.10,False)
  for lo,hi,c in [cub(-.50,1.55,0,.50,2.64,.045,'dark')]+a:
   q=w*.86+.015;sg=1 if side in 'SE' else -1
   if side in 'NS':m.append(cub(lo[0],lo[1],min(sg*(q+lo[2]),sg*(q+hi[2])),hi[0],hi[1],max(sg*(q+lo[2]),sg*(q+hi[2])),c))
   else:m.append(cub(min(sg*(q+lo[2]),sg*(q+hi[2])),lo[1],lo[0],max(sg*(q+lo[2]),sg*(q+hi[2])),hi[1],hi[0],c))
 m.extend([cub(-w,3.34,-w,w,3.52,w,'ivory'),cub(-w*.83,3.52,-w*.83,w*.83,3.68,w*.83,'cream')])
 for j in range(13):
  s=w*.79*(1-j/13);y=3.68+j*.21;m.append(cub(-s,y,-s,s,y+.22,s,'ivory'))
 m.extend([cub(-.06,6.41,-.06,.06,6.83,.06,'gold'),cub(-.22,6.65,-.06,.22,6.74,.06,'gold')]);return m
def generate(s):
 k=s.k;x0,x1,z0,z1=s.bounds;g=s.g
 if k=='catedral':
  # East faces the forecourt; retain both earlier towers and actual glass.
  s.windows('E',[(-1567,-1563),(-1559,-1555)],'pointed','ivory','tower_lancet')
  s.windows('N',[(-1569,-1563)],'pointed','ivory','nave_lancet_north')
  s.windows('S',[(-1569,-1563)],'pointed','ivory','nave_lancet_south')
  s.face('E',-10973.5,-1559,'central_rose_tracery',rose_medallion(-10973.5,-1558.4,1.15,'ivory'),.90,plane=5678)
  for u in (-10981.0,-10966.0):
   s.face('E',u,-1572,'tower_portal_moulding',arch(u,-1572.0,2.65,4.15,'pointed','ivory',.27,.20,False),.94,plane=5678)
   s.face('E',u,-1552,'belfry_oculus',rose_medallion(u,-1551.65,.67,'ivory'),.92,plane=5678)
   for y in (-1569.6,-1561.65,-1554.6,-1548.7):s.face('E',u,y,'tower_string_course',cornice(u,y,5.25,'ivory'),.80)
  s.face('E',-10973.5,-1572,'central_entrance_moulding',arch(-10973.5,-1572,2.15,3.8,'pointed','ivory',.29,.21,False),.90,plane=5678)
  for side in ('N','S'):
   for x in range(5635,5667,4):s.face(side,x+.5,-1571,'nave_buttress_capital',pilaster(x+.5,-1571.7,8.5,'ivory',.54),.83)
   s.band(side,-1561.4,5633,5667,'ivory','nave_cornice')
  # Cathedral furnishings on existing nave floor; keep the central aisle empty.
  for x in range(5639,5664,3):
   for z in (-10979.1,-10967.6):
    for y in (-1573,-1572,-1574):
     if s.floor('nave_pew',x+.5,y,z,pew(),90):break
  for y in (-1573,-1572): 
   if s.floor('sanctuary_altar',5636.5,y,-10973.5,altar(),90):break
 elif k=='alfandega':
  # Pale grey classical facade with three arches and balcony, not a fictional color scheme.
  for side in 'EWNS':
   s.windows(side,[(g+2,g+4),(g+6,g+7)],'round','ivory','classical_window_surround')
   a,b=(z0+2,z1-2) if side in 'EW' else (x0+2,x1-2)
   s.band(side,g+7.75,a,b,'ivory','alfandega_dentil_cornice')
   for u in np.arange(a+1.0,b-1.,5.):s.face(side,u,g+1,'quoined_pilaster',pilaster(u,g+1,6.5,'ivory',.55),.81)
  for u in (-11450.5,-11445.5,-11440.5):
   s.face('W',u,g+1,'three_portal_arch',arch(u,g+1,2.05,3.55,'round','ivory',.19,.16,False),.84)
  s.face('W',-11446.5,g+4.45,'central_balcony_balustrade',railing(-11446.5,g+4.45,8.5),.80,plane=6017)
  for side in 'EWNS':s.cladding(side,(g+2,g+8),'pale_stone_cladding','stone')
  for x in (6023.5,6043.5):
   for z in np.arange(-11460.5,-11430,4):
    for y in (g+1,g+2):
     if s.floor('biblioteca_bookcase',x,y,float(z),bookcase(),90):break
 elif k=='museu':
  # Old v1.2 architectural display shapes remain. Add only in genuinely clear volumes.
  for side in 'ENS':
   a,b=(z0+3,z1-3) if side=='E' else (x0+3,x1-3)
   s.band(side,g+8.1,a,b,'ivory','atheneu_upper_cornice')
   for u in np.arange(a+2,b-2,4.0):s.face(side,u,g+1.1,'atheneu_rusticated_base',cornice(u,g+1.1,2.6,'stone'),.9)
  for x in (6098.5,6110.5,6116.5):
   for z in (-10527.0,-10521.0,-10507.0,-10503.0):
    for y in (g+1,g+2,g+6):
     if s.floor('original_cultural_exhibit',x,y,z,case(int(x+z)),0):break
 elif k=='palacio':
  # Previous tagged shell, not the mismatched OSM node.
  for side in 'ESWN':
   a,b=(z0+3,z1-3) if side in 'EW' else (x0+3,x1-3)
   s.band(side,g+8.2,a,b,'ivory','palacio_dentil_cornice')
   s.windows(side,[(g+2,g+4),(g+6,g+8)],'round','ivory','palacio_arch_moulding')
   for u in np.arange(a+1,b-1,4.5):s.face(side,u,g+1.2,'palacio_fluted_pilaster',pilaster(u,g+1.2,6.6,'ivory',.54),.88)
  for x in np.arange(x0+5,x1-4,5):
   for z in (z0+5.5,z1-5.5):
    for y in (g+1,g+2):
     if s.floor('palacio_gallery_display',float(x),y,z,case(1),0):break
 elif k=='salvador':
  # Point sits within this saved narrow property; Laranjeiras-facing southern end.
  # Preserve entrances, add the source-specific cream pilasters, ogives and asymmetric upper silhouette.
  for u in (5931.8,5935.2,5939.7,5941.6):
   s.face('S',u,g+1,'salvador_cream_pilaster',pilaster(u,g+1,9.1,'cream',.56),.82)
  for u in (5932.9,5936.6,5940.4):
   s.face('S',u,g+1,'salvador_portal_ogive',arch(u,g+1,2.0,4.0,'pointed','cream',.25,.17,False),.83)
  for u in (5932.9,5940.4):
   s.face('S',u,g+6.6,'salvador_circular_tracery',rose_medallion(u,g+6.6,.67,'cream'),.95)
  s.face('S',5936.6,g+5.5,'salvador_central_lancet',arch(5936.6,g+5.5,1.7,5.0,'pointed','cream',.20,.14),.80)
  for u,w,h in [(5932.9,3.6,1.6),(5936.6,4.0,2.0),(5940.4,3.6,1.6)]:
   s.face('S',u,g+10.0,'salvador_gable_relief',pediment(u,g+10.0,w,h,'cream'),.99)
  for u,plane in ((5933.4,-11166),(5938.5,-11167)):
   for yy in (g+6,g+9):s.face('S',u,yy,'salvador_front_lancet_tracery',tracery(u,yy,2.55,2.8,'cream'),.96,plane=plane)
  for side in ('W','E'):
   s.windows(side,[(g+2,g+4),(g+6,g+8)],'pointed','cream','salvador_side_ogive')
   s.band(side,g+5.0,z0+4,z1-3,'cream','salvador_moulded_band')
  # Rooftop volume only if all actual roof supports and display air are verified.
  for x,z in [(5938.5,-11171.5),(5938.5,-11173.5)]:
   if any(s.floor('salvador_bell_tower',x,y,z,[( [a[0],a[1]*1.3,a[2]], [b[0],b[1]*1.3,b[2]], c) for a,b,c in tower()],0) for y in range(g+12,g+18)):break
  for x,z in [(5933.0,-11175.5),(5934.3,-11173.5)]:
   if any(s.floor('salvador_roof_gable',x,y,z,rooftop_gable(),0) for y in range(g+12,g+18)):break
  for side in 'SWEN':s.cladding(side,(g+2,g+14),'salvador_cream_masonry','cream')
 elif k=='fausto':
  # Maintain real square paths and the saved central monument, add street furniture just outside pedestrian ring.
  cx,cz=s.info['point']
  for a in np.linspace(0,math.tau,24,endpoint=False):
   if min(abs(math.sin(a)),abs(math.cos(a)))<.17:continue
   for radius,kind,model in [(22.0,'historic_park_bench',bench()),(24.8,'historic_planter',planter()),(28.0,'heritage_lamppost',lamp())]:
    x=cx+radius*math.cos(a);z=cz+radius*math.sin(a)
    for y in range(g-1,g+4):
     if s.floor(kind,x,y,z,model,90 if abs(math.cos(a))>abs(math.sin(a)) else 0):break
 return s.records
