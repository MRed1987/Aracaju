"""Rebuild only the mapped Mercado Antônio Franco in the verified v2.2 save.
Reference geometry: municipal 2020/2026 photographs, 2024 aerial photos, OSM 193467602.
Ground and collision blocks and all original sub-block details are stored in the save.
"""
from nbt import *
from scipy.spatial.transform import Rotation
import random,uuid,json
random.seed(1926)
W=World('package/saves/Aracaju Ultimate')
CX,CZ,Y=5967,-11632,-1576  # top of ground block, local coordinate system
X0,X1,Z0,Z1=-27,26,-26,26
F=range(4)
GOLD='yellow_concrete'; CREAM='smooth_sandstone'; WHITE='white_concrete'; RUST='orange_terracotta'; BRICK='red_terracotta'; STONE='polished_andesite'; DARK='gray_terracotta'; ZINC='light_gray_concrete'; IVORY='light_gray_wool'; WOOD='dark_oak_planks'
counts=collections.Counter(); display_ids=[]; text_ids=[]; marks=[]
def block(x,y,z,b,props=None):
 assert X0<=x<=X1 and Z0<=z<=Z1,(x,z)
 W.set(CX+int(x),Y+int(y),CZ+int(z),b,props)
def fill(xa,xb,ya,yb,za,zb,b,props=None):
 for x in range(xa,xb+1):
  for z in range(za,zb+1):
   for y in range(ya,yb+1):block(x,y,z,b,props)
def world(p):return np.array(p,float)+[CX,Y,CZ]
def rot(a):return Rotation.from_euler('y',90*a,degrees=True).as_matrix()
def display(p,s,b,R=None,group='architecture'):
 p=world(p);s=np.asarray(s,float);R=np.eye(3) if R is None else R
 assert min(s)>0 and np.isfinite(s).all()
 q=Rotation.from_matrix(R).as_quat();t=-R@(s/2);ident=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v23-antonio/'+str(len(display_ids)))
 e={'id':T(8,'minecraft:block_display'),'UUID':T(11,ident.bytes),'Pos':T(9,(6,p.tolist())),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v23','antonio_franco',group])),'Invulnerable':T(1,1),'NoGravity':T(1,1),'block_state':T(10,state(b)),'transformation':T(10,{'translation':T(9,(5,t.tolist())),'scale':T(9,(5,s.tolist())),'left_rotation':T(9,(5,q.tolist())),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'billboard':T(8,'fixed'),'view_range':T(5,.58 if group=='merchandise' else .85 if group in ('fixtures','courtyard','terrace') else 1.8),'width':T(5,float(max(2,s.max()*2))),'height':T(5,float(max(2,s.max()*2))),'shadow_radius':T(5,0.)}
 W.add_entity(p[0],p[2],e);display_ids.append(ident.bytes);counts[group]+=1
def beam(a,b,w,mat,depth=None,group='architecture'):
 a=np.asarray(a,float);b=np.asarray(b,float);v=b-a;L=np.linalg.norm(v)
 if L<.001:return
 yy=v/L;aux=np.array([0.,0.,1.]) if abs(yy[2])<.95 else np.array([1.,0.,0.]);xx=np.cross(yy,aux);xx/=np.linalg.norm(xx);zz=np.cross(xx,yy);display((a+b)/2,(w,L+.012,depth or w),mat,np.column_stack([xx,yy,zz]),group)
def text(p,msg,scale,yaw,colour='white'):
 p=world(p);ident=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v23-antonio/text/'+str(len(text_ids)))
 e={'id':T(8,'minecraft:text_display'),'UUID':T(11,ident.bytes),'Pos':T(9,(6,p.tolist())),'Rotation':T(9,(5,[float(-yaw),0.])), 'Tags':T(9,(8,['aracaju_v23','antonio_franco'])),'NoGravity':T(1,1),'Invulnerable':T(1,1),'text':T(8,json.dumps({'text':msg,'color':colour,'bold':True},ensure_ascii=False)),'billboard':T(8,'fixed'),'background':T(3,0),'shadow':T(1,0),'see_through':T(1,0),'line_width':T(3,450),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[scale]*3)),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'view_range':T(5,2.0)}
 W.add_entity(p[0],p[2],e);text_ids.append(ident.bytes)
def frame(i,o=(0,0,0),group='architecture'):
 R=rot(i);o=np.array(o,float)
 def p(u,y,d):return o+R@np.array([u,y,d])
 def d(u,y,n,s,b):display(p(u,y,n),s,b,R,group)
 def ln(a,b,w,mat,depth=None):beam(p(*a),p(*b),w,mat,depth,group)
 return p,d,ln,R
def rounddisc(p,d,u,y,n,r,mat,depth=.055,steps=24):
 for k in range(steps):
  a=-r+(k+.5)*2*r/steps;w=2*math.sqrt(max(0,r*r-a*a))
  d(u,y+a,n,(max(.01,w),2*r/steps+.006,depth),mat)
def ring(p,ln,u,y,n,r,w,mat,steps=32):
 for k in range(steps):
  a=math.tau*k/steps;b=math.tau*(k+1)/steps
  ln((u+r*math.cos(a),y+r*math.sin(a),n),(u+r*math.cos(b),y+r*math.sin(b),n),w,mat,.13)
def arch(p,d,ln,u,y,n,r,w,mat,steps=20,depth=.34):
 for k in range(steps):
  a=math.pi*k/steps;b=math.pi*(k+1)/steps
  ln((u+r*math.cos(a),y+r*math.sin(a),n),(u+r*math.cos(b),y+r*math.sin(b),n),w,mat,depth)
def light(x,y,z,level=15):
 if W.get(CX+x,Y+y,CZ+z) in AIR:block(x,y,z,'light',{'level':str(level)})
# Establish fresh original height grid and remove only the footprint's prior geometry.
# Southmost old generic frontage belongs to OSM square; retain north passage and adjacent streets.
for x in range(X0,X1+1):
 for z in range(Z0,Z1+1):
  for y in range(0,34):block(x,y,z,'air')
  a=random.random()
  floor='cobblestone' if a<.53 else 'andesite' if a<.78 else 'stone_bricks'
  if abs(x)<=2 or abs(z)<=2:floor='smooth_stone' if (x+z)%6==0 else 'stone_bricks'
  block(x,-1,z,floor)
# Outer perimeter facades; central arched gateways, commercial bays, red plinth,
# Ochre square piers. Block openings remain navigable; subblock geometry finishes their curves.
for i in F:
 p,d,ln,R=frame(i,group='facades')
 r=26.5 if i%2==0 else 27
 n=r-.5
 # assign actual block-to-side at the exterior
 def wallcell(u,y,b):
  a=p(u+.5,y,n);block(math.floor(a[0]+1e-8),y,math.floor(a[2]+1e-8),b)
 for u in range(-26,26):
  uc=u+.5
  c=min((abs(uc-a),a) for a in [-21,-15,-9,0,9,15,21])[1]
  gap=abs(uc-c)<(3.0 if c==0 else 1.65)
  for y in range(0,6):
   if gap and y< (5 if c==0 else 4):continue
   wallcell(u,y,BRICK if y==0 else GOLD if y<5 else CREAM)
 # continuous moulded bands, balustrade above
 d(0,.18,r+.04,(52,.35,.17),BRICK)
 d(0,5.55,r+.06,(52,.27,.39),CREAM);d(0,5.85,r+.1,(52,.20,.43),STONE)
 d(0,6.12,r+.04,(52,.28,.35),GOLD)
 d(0,7.17,r+.02,(52,.18,.38),CREAM)
 for u in np.arange(-25.5,26,.95):
  if abs(u)<3.5:continue
  # actual decorative perforated parapet, with diagonal lattice
  d(u,6.36,r,(.18,.18,.23),CREAM);d(u,6.96,r,(.18,.18,.23),CREAM)
  ln((u-.36,6.38,r),(u+.36,6.94,r),.115,CREAM,.16)
  ln((u+.36,6.38,r),(u-.36,6.94,r),.115,CREAM,.16)
 for u in [-26,-24,-18,-12,-6,-3.35,3.35,6,12,18,24,26]:
  d(u,2.7,r+.06,(.56,5.32,.42),GOLD)
  d(u,.47,r+.17,(.8,.85,.58),BRICK)
  d(u,5.4,r+.17,(.83,.32,.6),CREAM)
  d(u,6.68,r,(.73,1.3,.65),GOLD);d(u,7.44,r,(.95,.22,.85),STONE)
 # monumental entry with curve, tympanum, pilasters, red shutter above entry
 for u in [-3.35,3.35]:
  d(u,3.12,r+.15,(.84,6.25,.58),GOLD)
  d(u,5.73,r+.25,(1.02,.36,.78),CREAM);d(u,6.68,r+.18,(.88,1.3,.68),GOLD);d(u,7.49,r+.21,(1.15,.22,.98),STONE)
  d(u,7.78,r+.21,(.64,.36,.64),CREAM)
 # Restore half-arched infill zone above walkable portal, gold spandrel.
 for uu in np.arange(-3.0,3.01,.2):
  h=4.07+math.sqrt(max(0,3.05**2-uu**2))*.75
  if 6.37-h>.035:d(uu,(h+6.37)/2,r-.12,(.21,6.37-h,.58),GOLD)
 arch(p,d,ln,0,4.0,r+.18,3.06,.40,CREAM,30,.50)
 arch(p,d,ln,0,4.05,r+.4,3.43,.17,STONE,30,.18)
 d(0,3.75,r-.07,(5.4,.64,.31),BRICK)
 for uu in np.arange(-2.5,2.6,.35):d(uu,4.13,r-.08,(.06,.56,.11),WOOD)
 # central pediment sign
 d(0,6.37,r+.43,(5.6,.65,.16),GOLD)
 text(p(0,6.17,r+.54),'MERCADO ANTÔNIO FRANCO',.72,i*90,'white')
 # Storefronts/shutters/awnings, each nonidentical.
 for j,u in enumerate([-21,-15,-9,9,15,21]):
  col=['red_wool','blue_concrete','green_terracotta','yellow_terracotta','red_terracotta','dark_oak_planks'][(j+i)%6]
  d(u,3.95,r+.12,(4.0,.62,.40),col)
  d(u-1.74,2.03,r+.08,(.19,3.82,.35),CREAM);d(u+1.74,2.03,r+.08,(.19,3.82,.35),CREAM)
  if (j+i)%3!=0:
   R2=R@Rotation.from_euler('x',12,degrees=True).as_matrix()
   display(p(u,3.37,r+.66),(3.75,.12,1.3),col,R2,'facades')
   d(u,3.18,r+1.25,(3.75,.25,.10),col)
  if j%2==0:text(p(u,3.83,r+.34),['ARTESANATO','RESTAURANTE','LEMBRANÇAS','UTILIDADES','BORDADOS','REGIONAL'][j],.43,i*90)
  if (j+i)%4==1:
   d(u,1.75,r-.38,(3.08,3.5,.15),'gray_stained_glass')
   for uu in [-1,0,1]:d(u+uu,1.75,r-.25,(.08,3.5,.16),WOOD)
 # physical collision posts at parapet and corners, leaving decorative lattice visible
 for u in range(-24,25,6):wallcell(u,6,GOLD)
# Corners, entrance passage and terrace base. Main roof is an accessible ring only at exterior terrace.
for x in range(X0,X1+1):
 for z in range(Z0,Z1+1):
  r=max(abs(x+.5),abs(z+.5))
  if r>=22:
   block(x,5,z,CREAM if (x+z)%7==0 else 'stone_bricks')
   if (abs(x) in (25,26) and abs(z) in (25,26)):fill(x,x,0,5,z,z,GOLD)
  elif r>=12:
   # step structure wholly underneath continuous metal surface
   pitch=6.15+max(0,2.25-abs(r-17)*.45)
   h=math.floor(pitch)-1
   block(x,h,z,'glass' if 16<=r<=18 else ZINC if (x+z)%5 else 'smooth_stone')
# sloped continuous striped, trapezoidal roof sections. Rectangle strips fit mitred corners.
for i in F:
 p,d,ln,R=frame(i,group='roof')
 def roofh(r):return 6.15+max(0,2.25-abs(r-17)*.45)
 for slope,(ra,rb) in enumerate([(12,17),(17,22)]):
  for j in range(10):
   r0=ra+j*.5;r1=r0+.5;r=(r0+r1)/2;h=(roofh(r0)+roofh(r1))/2
   alpha=math.atan2(-(roofh(r1)-roofh(r0)),r1-r0)
   RR=R@Rotation.from_euler('x',alpha).as_matrix()
   # stripes from inner to outer along roof panels, intermittent silver blue-grey panels.
   for ix in range(math.floor(-r/1.9),math.ceil(r/1.9)):
    a=max(-r,ix*1.9);b=min(r,(ix+1)*1.9);u=(a+b)/2;ww=b-a
    if ww<.04:continue
    material='white_stained_glass' if 16<=r<=18 else 'gray_concrete' if ix%3==0 else 'light_gray_concrete' if ix%3==1 else 'white_concrete'
    display(p(u,h,r),(ww,.16,math.hypot(.5,roofh(r1)-roofh(r0))+.025),material,RR,'roof')
   # continuous narrow edge trim
  for u in np.arange(-rb+.4,rb,.72):
   if abs(u)>ra:continue
   ln((u,roofh(ra)+.09,ra),(u,roofh(rb)+.09,rb),.038,'gray_concrete')
 for u in [-20,-15,-10,-5,0,5,10,15,20]:
  if abs(u)<17:ln((u,8.48,17),(u,6.28,22),.09,STONE)
 # gutters, inner courtyard ochre parapet and clay-covered shade verandas
 d(0,6.13,12,(24.4,.22,.40),STONE);d(0,6.16,22,(44.1,.20,.35),STONE)
 for u in [-9,-3,3,9]:
  d(u,3.0,12.25,(.72,6,.72),GOLD);d(u,.38,12.14,(1,.68,.94),BRICK)
  d(u,5.54,12.13,(.89,.25,.95),CREAM)
 for u in [-6,0,6]:
  # open masonry arcades below the inner cornice
  arch(p,d,ln,u,3.2,12.25,2.6,.34,GOLD,16,.47)
  arch(p,d,ln,u,3.2,11.98,2.6,.18,CREAM,16,.14)
  d(u,5.84,12.08,(5.62,.36,.55),GOLD)
  # shallow segmental parapet profile over each arcade
  for k in range(12):
   a=-2.75+(k+.5)*5.5/12
   h=.24+.36*(1-(a/2.75)**2)
   d(u+a,6.11+h/2,12.02,(.47,h,.43),GOLD)
  ln((u-2.8,6.25,11.95),(u-1.8,6.53,11.95),.12,CREAM)
  ln((u-1.8,6.53,11.95),(u+1.8,6.53,11.95),.12,CREAM)
  ln((u+1.8,6.53,11.95),(u+2.8,6.25,11.95),.12,CREAM)
 # clay tiled inner courtyard awning, slope from 12 to 9.5 except central cross entrance.
 RR=R@Rotation.from_euler('x',-13,degrees=True).as_matrix()
 for u in np.arange(-11.25,11.5,.5):
  if abs(u)<2.9:continue
  display(p(u,4.48,10.8),(.51,.15,2.55),RUST if int(u*2)%3 else 'terracotta',RR,'roof')
  ln((u,4.18,9.5),(u,4.78,12.1),.065,'bricks')
 for u in [-10.7,-3.5,3.5,10.7]:
  d(u,2.02,9.55,(.15,4.05,.15),WOOD)
 # deep steel trusses: actual support geometry under roof
 for u in range(-19,20,5):
  if abs(u)>18:continue
  ln((u,5.8,12.4),(u,7.8,17),.13,DARK)
  ln((u,7.8,17),(u,5.8,21.5),.13,DARK)
  ln((u,5.82,12.4),(u,5.82,21.5),.13,DARK)
  ln((u,5.82,16),(u,7.75,17),.09,DARK)
  ln((u,5.82,18),(u,7.75,17),.09,DARK)
 for r in [13,17,21]:
  ln((-r+.3,5.82,r),(r-.3,5.82,r),.10,DARK)
# Four diagonal hip flashings conceal the intersections of the trapezoidal roof panels.
for sx in [-1,1]:
 for sz in [-1,1]:
  beam((sx*12,6.32,sz*12),(sx*17,8.52,sz*17),.45,'smooth_quartz',.20,'roof')
  beam((sx*17,8.52,sz*17),(sx*22,6.32,sz*22),.45,'smooth_quartz',.20,'roof')
# Tower base 9 m with four open arched portal faces and square upper drum.
for x in range(-5,5):
 for z in range(-5,5):
  if abs(x+.5)>3.1 and abs(z+.5)>3.1:fill(x,x,0,4,z,z,GOLD)
  if abs(x+.5)<=4.5 and abs(z+.5)<=4.5:fill(x,x,5,7,z,z,GOLD)
for i in F:
 p,d,ln,R=frame(i,group='tower')
 for u in [-3.85,3.85]:
  d(u,2.35,4.69,(1.10,4.70,.57),GOLD)
  d(u,.52,4.89,(1.48,1.,.76),BRICK)
  d(u,1.05,4.89,(1.29,.19,.76),CREAM)
  d(u,3.73,4.92,(1.42,.34,.82),CREAM)
  d(u,4.18,4.82,(1.02,.33,.62),GOLD)
 arch(p,d,ln,0,3.25,4.62,3.15,.66,GOLD,30,.72)
 arch(p,d,ln,0,3.25,5.02,3.15,.24,CREAM,30,.18)
 # ochre spandrel behind pointed stepped pediment
 for u in np.arange(-4.4,4.41,.2):
  yhigh=7.65-abs(u)*.46;ylow=5.0
  if abs(u)<3.15:ylow=max(ylow,3.25+math.sqrt(3.15**2-u*u)+.27)
  if yhigh>ylow:d(u,(yhigh+ylow)/2,4.57,(.21,yhigh-ylow,.58),GOLD)
 for k in [-1,1]:
  ln((0,7.66,4.92),(k*4.45,5.61,4.92),.40,STONE,.70)
  ln((0,7.51,5.11),(k*4.45,5.46,5.11),.16,CREAM,.26)
 ring(p,ln,0,6.84,5.05,.49,.18,CREAM,20)
 rounddisc(p,d,0,6.84,5.06,.34,STONE,.1,12)
 for y,wide,h,b in [(7.88,9.5,.21,CREAM),(8.2,8.6,.45,GOLD),(9.05,7.6,1.4,GOLD),(9.82,8.05,.19,CREAM),(10.02,7.5,.21,STONE)]:
  d(0,y,wide/2-.16,(wide,h,.36),b)
# Smooth reddish taper proportioned to photographs, avoiding block-size steps.
# display bands are closely adjacent, with an opaque full-block core contained entirely.
for k in range(58):
 h=10.12+(k+.5)*14.25/58;r=3.47-(h-10.12)*.134
 display((0,h,0),(2*r,14.25/58+.008,2*r),'orange_terracotta',group='tower')
for y in range(10,24):
 r=3.47-(y+1-10.12)*.134
 for x in range(-4,4):
  for z in range(-4,4):
   if max(abs(x+.5),abs(z+.5))+.5<=r: block(x,y,z,RUST)
def rn(h):return 3.47-(h-10.12)*.134
for i in F:
 p,d,ln,R=frame(i,group='tower')
 for sgn in [-1,1]:ln((sgn*3.47,10.12,3.51),(sgn*rn(24.37),24.37,rn(24.37)+.04),.115,CREAM)
 for h,H in [(13.4,3.3),(21.15,2.45)]:
  d(0,h,rn(h)+.05,(.56,H,.15),CREAM)
  ln((0,h-H/2+.24,rn(h-H/2+.24)+.12),(0,h+H/2-.24,rn(h+H/2-.24)+.12),.20,STONE,.13)
 h=17.5;n=rn(h)+.14
 rounddisc(p,d,0,h,n,.65,CREAM,.17,24);rounddisc(p,d,0,h,n+.13,.45,'gray_concrete',.10,18)
 ring(p,ln,0,h,n+.18,.59,.12,CREAM,24)
 d(0,h,n+.21,(.10,.66,.08),DARK)
# narrow yellow clock chamber with bevel collar and short grey hip cap
fill(-1,0,24,27,-1,0,GOLD)
display((0,24.51,0),(3.48,.35,3.48),CREAM,group='tower')
display((0,26.06,0),(3.62,2.96,3.62),GOLD,group='tower')
display((0,27.56,0),(3.94,.27,3.94),CREAM,group='tower')
for k in range(10):
 w=3.75-(k+.5)*.315
 display((0,27.76+(k+.5)*.118,0),(w,.125,w),STONE,group='tower')
display((0,29.03,0),(.18,.32,.18),'iron_block',group='tower')
for i in F:
 p,d,ln,R=frame(i,group='tower')
 y=26.03;n=1.87
 rounddisc(p,d,0,y,n,1.22,CREAM,.12,32)
 rounddisc(p,d,0,y,n+.10,1.035,'black_concrete',.11,36)
 ring(p,ln,0,y,n+.19,1.13,.14,'smooth_quartz',36)
 for k in range(60):
  a=k*math.tau/60;rr=.96 if k%5==0 else .97;ri=.76 if k%5==0 else .89
  ln((ri*math.sin(a),y+ri*math.cos(a),n+.18),(rr*math.sin(a),y+rr*math.cos(a),n+.18),.071 if k%5==0 else .024,'white_concrete',.065)
 # stylized traditional metal hands, at 10:10 as photographed clock time varies
 ln((0,y,n+.26),(-.50,y+.33,n+.26),.11,'white_concrete',.09)
 ln((0,y,n+.27),(.72,y+.47,n+.27),.075,'white_concrete',.08)
 rounddisc(p,d,0,y,n+.30,.095,'gold_block',.06,10)
# Lamps and ventilated central courtyard, walkable under all four arch faces.
for i in F:
 p,d,ln,R=frame(i,group='fixtures')
 d(0,2.8,4.32,(.13,.8,.13),DARK);d(0,2.21,4.32,(.39,.42,.39),'glowstone')
 for u in [-15,-10,-5,0,5,10,15]:
  for n in [15.4,20.1]:
   if abs(u)>n-1:continue
   d(u,5.55,n,(.055,.7,.055),DARK);d(u,5.13,n,(.31,.2,.31),'glowstone')
   a=p(u,4,n);light(int(math.floor(a[0])),4,int(math.floor(a[2])),15)
for x,z in [(0,0),(1,3),(-3,1),(-7,0),(7,0),(0,7),(0,-7)]:light(x,3,z,14)
print('shell & tower',dict(counts),flush=True)
# Reference-based artisanal market stock. Each stall has unique stock distribution,
# shelf heights, palette and product profiles (rather than generic colored cubes).
FAB=['red_wool','yellow_wool','blue_wool','white_wool','cyan_terracotta','orange_wool','pink_wool','green_wool','purple_wool']
POT=['terracotta','orange_terracotta','brown_terracotta','red_terracotta','yellow_terracotta','cyan_terracotta']
BASK=['hay_block','oak_planks','birch_planks','stripped_oak_wood','brown_terracotta']
def craft(i,u,n,face,typ,index):
 p0=rot(i)@np.array([u,0,n]);yaw=(i+2)%4 if face<0 else i
 p,d,ln,R=frame(yaw,p0,group='merchandise')
 # physical counter collision only; shelves and objects stored as display details.
 for a in [-1,0,1]:
  P=p(a+.5,0,.28)
  block(math.floor(P[0]),0,math.floor(P[2]),'spruce_planks')
 d(0,.88,.25,(3.75,.22,1.34),'spruce_planks')
 d(0,.38,.83,(3.7,.74,.075),'dark_oak_planks')
 for a in [-1.76,1.76]:d(a,1.94,-.66,(.10,3.8,.12),WOOD)
 d(0,3.72,-.66,(3.68,.12,.16),WOOD)
 for y in [1.50,2.27,3.03]:
  d(0,y,-.68,(3.68,.13,.69),'spruce_planks')
 # hanging wall textiles, decorated by stripes
 if typ in ['textiles','hammocks','mixed']:
  for j in range(5):
   a=-1.42+j*.70;h=random.uniform(.8,1.42);c=FAB[(index+j*2)%len(FAB)]
   d(a,3.68-h/2,-.95,(.59,h,.075),c)
   for k in range(3):d(a,3.68-h+(k+.5)*.11,-.898,(.60,.055,.028),FAB[(index+j+k+3)%len(FAB)])
   for k in [-.20,0,.20]:d(a+k,3.68-h-.09,-.94,(.035,.18,.035),'white_wool')
 if typ in ['hammocks','mixed']:
  for h,cc,offset in [(3.5,FAB[index%len(FAB)],0),(3.25,'white_wool',-.06)]:
   points=[]
   for k in range(15):
    a=-1.74+3.48*k/14;yy=h-.95*(1-(a/1.74)**2);points.append((a,yy,.84+offset))
   for a,b in zip(points,points[1:]):ln(a,b,.12,cc,.52)
   for sign in [-1,1]:
    for k in range(4):ln((sign*1.77,3.78,.65),(sign*(1.55-k*.10),3.25-k*.05,1.07 if k%2 else .59),.026,'birch_planks')
 def vessel(a,h,b,rad,mat):
  for k,f in enumerate([.70,1.0,1.0,.73,.60]):
   z=rad*f;d(a,h+(.095+k*.10),b,(z*2,.104,z*2),mat)
  d(a,h+.60,b,(rad*1.36,.095,rad*1.36),mat)
  d(a,h+.655,b,(rad*.90,.029,rad*.90),'brown_terracotta')
 def basket(a,h,b,rad):
  # stepped wicker tub, visible lip, woven striped slats and dark hollow
  for k in range(4):
   rr=rad*(.74+.087*k)
   d(a,h+.055+k*.095,b,(rr*2,.091,rr*2),BASK[(index+k)%len(BASK)])
  d(a,h+.44,b,(rad*2.08,.105,rad*2.08),'birch_planks')
  d(a,h+.50,b,(rad*1.60,.035,rad*1.60),'brown_terracotta')
  for s in [-1,1]:ln((a+s*rad*.72,h+.34,b),(a+s*rad*.72,h+.61,b),.045,'oak_planks')
 def hat(a,h,b,rad,mat):
  # wide flattened octagonal brim and small crown
  d(a,h+.055,b,(rad*2,.09,rad*1.45),mat)
  d(a,h+.06,b,(rad*1.45,.09,rad*2),mat)
  d(a,h+.19,b,(rad*.86,.22,rad*.86),mat)
  d(a,h+.14,b,(rad*.90,.06,rad*.90),'brown_terracotta')
 if typ in ['ceramics','mixed']:
  for a in [-1.45,-.48,.48,1.45]:
   vessel(a,1.02,.41,random.uniform(.20,.29),POT[(index+round(a*3))%len(POT)])
  for y in [1.57,2.34,3.10]:
   for j in range(5):
    a=-1.40+j*.70
    if y==3.10 and typ=='mixed':continue
    vessel(a,y,-.59,.16+random.random()*.04,POT[(j+index+int(y*4))%len(POT)])
 elif typ in ['baskets','hammocks']:
  for a in [-1.1,0,1.1]:
   basket(a,1.02,.39,.39)
  for a in [-1.24,1.24]:
   basket(a,0,1.07,.42)
  for y in [1.57,2.34]:
   for j in range(4):hat(-1.36+j*.9,y,-.58,.30,BASK[(j+index)%len(BASK)])
 elif typ=='textiles':
  for j in range(6):
   a=-1.55+j*.62;h=1.05
   for k in range(4):d(a,h+.11+k*.10,.29,(.53,.10,.65),FAB[(j+k+index)%len(FAB)])
  for y in [1.57,2.34]:
   for j in range(5):d(-1.40+j*.70,y+.18,-.56,(.58,.34,.44),FAB[(j+index+int(y))%len(FAB)])
 else:
  # regional spice/food specialties in jars, woven packets, colorful bottled goods
  for j in range(6):
   a=-1.5+j*.60
   d(a,1.16,.33,(.52,.29,.62),'oak_planks')
   d(a,1.38,.33,(.46,.17,.54),['yellow_terracotta','orange_terracotta','red_terracotta','white_terracotta','brown_terracotta','green_terracotta'][j])
  for y in [1.57,2.34,3.10]:
   for j in range(8):
    a=-1.48+j*.42
    d(a,y+.23,-.60,(.23,.42,.23),['green_terracotta','yellow_terracotta','brown_terracotta','red_terracotta'][(j+index)%4])
    d(a,y+.46,-.60,(.16,.09,.16),'white_concrete')
 # sign above shelf, not obscuring merchandise.
 title={'textiles':'BORDADOS E RENDAS','baskets':'CESTARIA','ceramics':'CERÂMICA','hammocks':'REDES E BOLSAS','mixed':'ARTESANATO SERGIPANO','spice':'TEMPEROS DA TERRA'}[typ]
 d(0,3.90,-.67,(3.62,.36,.15),['blue_terracotta','brown_terracotta','red_terracotta'][index%3])
 text(p(0,3.78,-.56),title,.43,yaw*90)
 marks.append((typ,index))
# Continuous unobstructed aisles: interior-facing stalls line outer wall, smaller row
# against courtyard masonry. Leave 6m cross aisles at central entrances.
typs=['ceramics','hammocks','textiles','baskets','mixed','spice']
for i in F:
 for j,u in enumerate([-17.5,-12.5,-7.5,7.5,12.5,17.5]):
  craft(i,u,20.3,-1,typs[(j+i*2)%6],i*6+j)
 for j,u in enumerate([-8,8]):
  craft(i,u,13.3,1,typs[(j+i+3)%6],24+i*2+j)
# Colorful suspended São João pennants are a seasonal, removable interpretation.
for i in F:
 p,d,ln,R=frame(i,group='fixtures')
 for u in [-12,0,12]:
  if abs(u)>12:continue
  ln((u,4.76,14.4),(u,4.76,19.1),.035,WOOD)
  for k in range(8):
   n=14.7+k*.55;c=FAB[(k+u+i)%len(FAB)]
   for j in range(3):d(u,4.63-j*.095,n,(.055,.10,.40-j*.11),c)
# Accessible terrace with small cafes, buffet tables, parasol-style white roof pavilions.
# Caçarola: river-facing upper dining area, approximate furniture and awning placement.
for i in F:
 p,d,ln,R=frame(i,group='terrace')
 for u in [-20,-13,13,20]:
  # covered pavilions, shallow tent pyramid gray-white roof on edge terrace.
  for a in [-2.7,2.7]:
   for n in [22.8,25.9]:d(u+a,7.6,n,(.12,3.0,.12),'gray_concrete')
  # gabled canvas canopy, four pitched sections
  for k in range(11):
   a=-2.85+(k+.5)*5.7/11;h=8.74+.82*(1-abs(a)/2.85)
   aa=math.atan2(-math.copysign(.82,a),2.85)
   display(p(u+a,h,24.3),(.55,.085,3.4),'white_wool',R@Rotation.from_euler('z',aa).as_matrix(),'terrace')
  d(u,8.65,26.0,(5.7,.30,.15),'white_wool')
  if i==1 and u==13:text(p(u,8.54,26.10),'CAÇAROLA',.72,90,'dark_gray')
  # dining tables and red chairs; keep pedestrian access along inner terrace
  for a in [-1.65,1.65]:
   n=24.35
   d(u+a,6.69,n,(1.18,.13,1.05),'white_wool')
   d(u+a,6.34,n,(.16,.68,.16),WOOD)
   for off in [-.74,.74]:
    d(u+a+off,6.23,n,(.40,.11,.44),'red_wool')
    d(u+a+off*1.24,6.52,n,(.10,.60,.44),'red_wool')
   for k in [-.32,.32]:
    d(u+a+k,6.81,n,(.28,.045,.30),'white_concrete')
    d(u+a+k,6.91,n+.27,(.10,.18,.10),'glass')
 # stairs: one run along inner edge at a corner (actual position not surveyed)
# A solid staircase to the east terrace, 6 one-metre risers and generous width.
for x in [22,23]:
 for k in range(6):
  fill(x,x,0,k,-10+k,-10+k,'stone_bricks')
# Put real barrier railing at inner terrace edge, with broad slit access at stairs.
for i in F:
 p,d,ln,R=frame(i,group='terrace')
 for u in range(-20,21,2):
  if i==1 and -12<u<-2:continue
  a=p(u+.25,6,22.3);block(math.floor(a[0]),6,math.floor(a[2]),'stone_brick_wall')
# Four shaded restaurant tables in courtyard corners, with realistic red seats.
for i in F:
 p,d,ln,R=frame(i,group='courtyard')
 for u in [-7.3,7.3]:
  n=8
  d(u,.81,n,(1.33,.12,1.08),'white_wool');d(u,.40,n,(.14,.79,.14),WOOD)
  for s in [-1,1]:
   d(u+s*.84,.44,n,(.48,.12,.46),'red_wool');d(u+s*1.05,.72,n,(.11,.65,.49),'red_wool')
# Remove prior v2.2 entities belonging to this market, preserve all others byte-for-byte
# as semantic NBT trees. Old v1-v2 market details inside target cleared only if known tagged.
retired=0;ec=collections.defaultdict(dict);tc=collections.defaultdict(dict);snapshots={}
keys=set(W.entities)
keys.update((x,z) for x in range((CX-31)//16,(CX+31)//16+1) for z in range((CZ-31)//16,(CZ+31)//16+1))
for cx,cz in sorted(keys):
 src=W.region(cx,cz,'entities');old=read_region_chunk(src,cx,cz)
 if old:n,d=Reader(old).root()
 else:n='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))}
 orig=listv(d,'Entities');keep=[]
 for e in orig:
  tags=listv(e,'Tags')
  if 'antonio_franco' in tags and 'aracaju_v22' in tags:retired+=1;continue
  keep.append(e)
 new=W.entities.get((cx,cz),[])
 if len(keep)!=len(orig) or new:
  d['Entities']=T(9,(10,keep+new));ec[(cx//32,cz//32)][cx%32+32*(cz%32)]=encode(n,d)
for (cx,cz),c in W.chunks.items():
 if c.changed:tc[(cx//32,cz//32)][cx%32+32*(cz%32)]=c.save()
# Verify untouched chunk bytes even within rewritten regions, full decode for all changed.
for kind,groups in [('region',tc),('entities',ec)]:
 for (rx,rz),updates in groups.items():
  src=W.root/kind/f'r.{rx}.{rz}.mca';tmp=Path('stage')/kind/src.name
  rewrite_region(src,updates,tmp)
  for k in range(1024):
   cx,cz=rx*32+k%32,rz*32+k//32
   actual=read_region_chunk(tmp,cx,cz)
   if k in updates:assert actual==updates[k];Reader(actual).root()
   else:assert actual==read_region_chunk(src,cx,cz)
  os.replace(tmp,src)
# Test actual new entity UUID uniqueness and expected retirement.
assert len(set(display_ids+text_ids))==len(display_ids)+len(text_ids)
assert retired==976, f'Expected 974 old block displays + 2 text displays, found {retired}'
assert len(tc)==1 and len(ec)==1,(tc.keys(),ec.keys())
V=World(W.root)
arrivals={'antonio_franco':(0,0,-8),'antonio_entrada':(-29,0,0),'antonio_artesanato':(-10,0,16),'antonio_cacarola':(23,6,4),'antonio_panorama':(40,38,33)}
for key,(x,y,z) in arrivals.items():
 assert V.get(CX+x,Y+y,CZ+z) in AIR and V.get(CX+x,Y+y+1,CZ+z) in AIR,(key,V.get(CX+x,Y+y,CZ+z),V.get(CX+x,Y+y+1,CZ+z))
# Ensure at least a three-block wide open path through each central entrance/under tower.
for i in F:
 R=rot(i)
 for n in range(6,26):
  for u in [-1,0,1]:
   a=R@np.array([u+.25,0,n+.25]);x,z=math.floor(a[0]),math.floor(a[2])
   assert V.get(CX+x,Y,CZ+z) in AIR and V.get(CX+x,Y+1,CZ+z) in AIR,(i,x,z)
validation={'base_release':'v2.2.0','retired_v22_market_entities':retired,'new_block_displays':len(display_ids),'new_text_displays':len(text_ids),'detail_counts':dict(counts),'stalls':len(marks),'stall_types':dict(collections.Counter(t for t,j in marks)),'block_edit_operations':sum(c.edits for c in W.chunks.values()),'terrain_chunks':sum(map(len,tc.values())),'entity_chunks':sum(map(len,ec.values())),'affected_region_files':[f'{kind}/r.{rx}.{rz}.mca' for kind,groups in [('region',tc),('entities',ec)] for rx,rz in groups],'verified_untouched_chunks_inside_changed_regions':2048-sum(map(len,tc.values()))-sum(map(len,ec.values())),'footprint_m':[54,53],'tower_height_m_approx':29.19,'verified_arrivals':{k:[CX+x,Y+y,CZ+z] for k,(x,y,z) in arrivals.items()},'in_game_tested':False,'notes':'OSM footprint; dimensions and tenant interiors reconstructed from photographs, not a survey.'}
Path('antonio_validation.json').write_text(json.dumps(validation,indent=2))
print(json.dumps(validation,indent=2),flush=True)
