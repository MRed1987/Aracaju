"""Original 1:1-scale cuboid item-display models. No third-party model assets."""
import json, random, zipfile, shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent
R=P/'resource_overlay';A=R/'assets/aracaju';T=A/'textures/item';M=A/'models/item';I=A/'items'
for p in (T,M,I):p.mkdir(parents=True,exist_ok=True)
COLORS={'rubber':(27,30,31),'rim':(173,180,185),'hub':(85,89,92),'glass':(44,79,91),'glass_hi':(123,181,190),'black':(27,38,44),'white':(230,235,230),'silver':(179,189,190),'light':(255,244,184),'tail':(213,34,32),'amber':(246,164,42),'teal':(30,143,147),'green':(72,144,72),'blue':(42,94,153),'red':(171,43,43),'cream':(230,208,163),'wood':(112,66,33),'wood_hi':(163,102,47),'horse':(137,80,43),'horse_dark':(66,41,30),'horse_light':(208,162,100),'rope':(119,87,61),'canvas':(244,227,187),'navy':(32,66,97),'orange':(231,110,43),'seat':(64,78,88)}
for name,rgb in COLORS.items():
 rng=random.Random(name);im=Image.new('RGB',(16,16));im.putdata([tuple(max(0,min(255,c+rng.choice([-3,-1,0,1,3]))) for c in rgb) for _ in range(256)]);im.save(T/f'{name}.png')
def sign(name,label,bg,fg,sz=(128,32)):
 im=Image.new('RGB',sz,bg);d=ImageDraw.Draw(im);f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',max(10,int(sz[1]*.70)));box=d.textbbox((0,0),label,font=f);d.text(((sz[0]-(box[2]-box[0]))/2,(sz[1]-(box[3]-box[1]))/2-box[1]),label,font=f,fill=fg);im.save(T/f'{name}.png')
sign('destination','ARACAJU',(21,25,26),(255,202,73))
sign('bus_side','ARACAJU • TRANSPORTE',(23,107,112),(247,250,242),(256,32))
sign('boat_side','RIO • SERGIPE',(32,66,97),(245,245,225))
sign('plate','BRA 2A21',(218,226,228),(39,50,53),(96,24))
class Model:
 def __init__(self):self.e=[];self.geometry=[]
 def box(self,x,y,z,X,Y,Z,mat,faces=None):
  assert X>x and Y>y and Z>z,(x,y,z,X,Y,Z)
  a=[round(8+4*v,3) for v in (x,y,z)];b=[round(8+4*v,3) for v in (X,Y,Z)]
  assert min(a)>=-16 and max(b)<=32,(a,b)
  f={k:{'texture':'#'+(faces or {}).get(k,mat),'uv':[0,0,16,16]} for k in ('north','south','east','west','up','down')}
  self.e.append({'from':a,'to':b,'faces':f});self.geometry.append({'from':[x,y,z],'to':[X,Y,Z],'material':mat})
 def wheel(self,x,z,r=.37,th=.18):
  # faceted tyre, wheel centre .39m above road. Axle runs across X.
  for a,b,w in [(-.72,.72,1),(-1,1,.70),(-.93,.93,.88)]:
   self.box(x-th/2,r+a*r,z-w*r,x+th/2,r+b*r,z+w*r,'rubber')
  side=1 if x>0 else -1
  lo=x+side*th/2-.022;hi=x+side*th/2+.022
  self.box(min(lo,hi),r-.53*r,z-.53*r,max(lo,hi),r+.53*r,z+.53*r,'rim')
  self.box(min(lo,hi)-.01,r-.18*r,z-.18*r,max(lo,hi)+.01,r+.18*r,z+.18*r,'hub')
 def save(self,name):
  textures={k:'aracaju:item/'+k for k in sorted({v['texture'][1:] for e in self.e for v in e['faces'].values()})}
  (M/f'{name}.json').write_text(json.dumps({'ambientocclusion':False,'textures':textures,'elements':self.e},separators=(',',':')))
  (I/f'{name}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/'+name}},separators=(',',':')))
  return self.geometry
def bus(color):
 m=Model();b=m.box
 b(-.94,.37,-3.22,.94,.67,3.22,'black');b(-1.03,.66,-3.37,1.03,1.44,3.37,'white');b(-1.04,.67,-3.38,1.04,.97,3.38,color)
 b(-1.02,1.43,-3.33,1.02,2.77,3.33,'white');b(-.98,2.77,-3.23,.98,2.90,3.23,'white')
 b(-.73,2.90,-.92,.73,3.03,.94,'silver')
 # Larger windows with vertical posts and lower trim.
 for side in (-1,1):
  x=side*1.026;lo=x-.012;hi=x+.012
  for z in np.arange(-2.87,2.75,.91):
   b(lo,1.55,float(z),hi,2.55,float(z+.78),'glass');b(lo-.002,2.47,float(z),hi+.002,2.52,float(z+.78),'glass_hi')
  b(lo,1.10,-2.62,hi,1.40,2.50,color,{'east':'bus_side','west':'bus_side'})
  b(lo-.01,.55,-2.78,hi+.01,.73,2.72,'black')
 # front at local -Z; windscreen, sign, headlights, mirrors, numberplate
 b(-.91,1.45,-3.39,.91,2.50,-3.35,'glass');b(-.025,1.45,-3.41,.025,2.50,-3.39,'black')
 b(-.72,2.56,-3.405,.72,2.75,-3.38,'destination')
 b(-.97,.78,-3.405,-.64,1.03,-3.38,'light');b(.64,.78,-3.405,.97,1.03,-3.38,'light')
 b(-.48,.61,-3.405,.48,.75,-3.38,'black');b(-.25,.78,-3.408,.25,.90,-3.385,'plate')
 b(-.77,1.55,3.337,.77,2.45,3.38,'glass')
 for side in (-1,1):
  x=side*.85;b(x-.12,.78,3.375,x+.12,1.12,3.4,'tail');b(x-.10,1.13,3.375,x+.10,1.22,3.4,'amber')
  x=side*1.07
  for z in (-2.03,2.04):m.wheel(x,z,.42,.18)
  b(min(side*1.01,side*1.15),1.81,-3.05,max(side*1.01,side*1.15),2.02,-2.92,'black')
 # two passenger doors: framing and panels, within body envelope
 b(1.034,.72,-2.72,1.054,2.42,-1.92,'black')
 for z in (-2.66,-2.28):b(1.055,.95,z,1.065,2.32,z+.33,'glass')
 b(1.054,.72,-2.34,1.067,2.45,-2.30,'silver')
 return m
def car(color):
 m=Model();b=m.box
 b(-.72,.27,-1.78,.72,.53,1.78,'black');b(-.82,.48,-1.87,.82,1.01,1.87,color)
 b(-.79,1.01,-1.77,.79,1.11,1.66,color)
 b(-.68,1.11,-.90,.68,1.39,1.00,'glass');b(-.65,1.39,-.75,.65,1.51,.85,color)
 b(-.81,.50,-1.89,.81,.65,-1.82,'black');b(-.81,.50,1.82,.81,.65,1.89,'black')
 b(-.69,.75,-1.89,-.42,.97,-1.86,'light');b(.42,.75,-1.89,.69,.97,-1.86,'light')
 b(-.42,.73,-1.89,.42,.89,-1.87,'black');b(-.2,.65,-1.893,.2,.77,-1.87,'plate')
 b(-.70,.73,1.87,-.47,.96,1.89,'tail');b(.47,.73,1.87,.70,.96,1.89,'tail')
 for side in (-1,1):
  x=side*.83
  b(x-.015,.71,-.24,x+.015,.76,-.07,'silver');b(x-.015,.71,.67,x+.015,.76,.84,'silver')
  b(side*.68-.025,1.11,-.02,side*.68+.025,1.40,.035,color)
  for z in (-1.16,1.14):m.wheel(x,z,.32,.16)
 return m
def cart(pose):
 m=Model();b=m.box
 # Cart tray and passenger bench, horse in front.
 b(-.70,.40,.05,.70,.60,2.22,'wood');b(-.72,.60,.05,-.64,.96,2.22,'wood_hi');b(.64,.60,.05,.72,.96,2.22,'wood_hi')
 b(-.65,.60,2.12,.65,1.00,2.22,'wood_hi');b(-.60,.83,.63,.60,.99,1.09,'seat')
 for x in (-.68,.68):
  m.wheel(x,1.21,.48,.13);b(x-.035,.65,-1.07,x+.035,.73,.60,'wood')
 # horse torso, neck, head, ears, mane, saddle and reins
 b(-.35,.93,-1.62,.35,1.56,-.39,'horse');b(-.25,1.42,-1.91,.25,2.00,-1.35,'horse')
 b(-.22,1.72,-2.23,.22,2.13,-1.76,'horse');b(-.20,1.54,-2.28,.20,1.78,-1.87,'horse_light')
 for x in (-.13,.13):b(x-.055,2.13,-1.98,x+.055,2.29,-1.82,'horse_dark')
 b(-.09,1.73,-1.45,.09,2.06,-1.18,'horse_dark');b(-.10,.81,-.40,.10,1.33,-.18,'horse_dark')
 b(-.38,1.39,-1.20,.38,1.57,-.77,'rope')
 for side in (-1,1):
  for fore,z in enumerate((-1.54,-.58)):
   delta=(.12 if (side==1)^bool(fore)^bool(pose) else -.12)
   x=side*.23;b(x-.10,.47,z-.10,x+.10,1.03,z+.10,'horse')
   b(x-.085,.13,z-.10+delta,x+.085,.53,z+.10+delta,'horse');b(x-.11,.02,z-.14+delta,x+.11,.18,z+.14+delta,'horse_dark')
  x=side*.22;b(x-.025,1.92,-2.00,x+.025,1.98,-1.94,'black')
 return m
def boat(color):
 m=Model();b=m.box
 b(-.88,-.08,-2.22,.88,.25,2.35,'navy')
 b(-1.18,.18,-2.27,1.18,.48,2.52,color);b(-.79,.18,-2.67,.79,.48,-2.27,color)
 b(-1.22,.48,-2.32,-1.03,.85,2.51,'white');b(1.03,.48,-2.32,1.22,.85,2.51,'white')
 b(-.86,.48,-2.68,.86,.81,-2.32,'white');b(-1.04,.48,2.33,1.04,.81,2.56,'white')
 b(-1.02,.34,-2.15,1.02,.48,2.34,'wood_hi')
 for z in (-1.33,-.48,.37,1.22):b(-.91,.52,z,.91,.72,z+.29,'cream')
 for x in (-.97,.97):
  for z in (-1.48,1.73):b(x-.037,.78,z-.037,x+.037,2.25,z+.037,'silver')
 b(-1.13,2.22,-1.68,1.13,2.36,1.94,'canvas')
 b(-.36,.40,2.54,.36,.91,2.78,'black')
 return m
import numpy as np
models={}
for n,c in [('bus_teal','teal'),('bus_green','green')]:models[n]=bus(c).save(n)
for n,c in [('car_blue','blue'),('car_white','white'),('car_red','red'),('car_silver','silver')]:models[n]=car(c).save(n)
for i in range(2):models['cart_'+str(i)]=cart(i).save('cart_'+str(i))
for n,c in [('boat_orange','orange'),('boat_teal','teal')]:models[n]=boat(c).save(n)
(P/'model_geometry.json').write_text(json.dumps(models,separators=(',',':')))
print('Built',len(models),'original 3D models with',sum(len(v) for v in models.values()),'cuboids')
