"""Original 1:1 street furniture. Cuboid coordinates in meters, scale 8.
Model front is -Z. All shapes are created for this world, no external artwork.
"""
from pathlib import Path
import math,json,random,hashlib
from PIL import Image,ImageDraw,ImageFont
COLORS={'metal':(121,132,137),'zinc':(176,185,184),'dark':(48,58,61),'black':(27,30,30),
 'white':(241,238,222),'cream':(220,210,185),'yellow':(238,196,63),'blue':(22,72,131),
 'teal':(30,111,125),'green':(39,112,70),'red':(186,47,44),'amber':(239,169,39),
 'lamp':(255,244,198),'wood':(130,87,51),'wood_dark':(89,64,43),'concrete':(161,159,151),
 'leaf':(52,115,53),'leaf_light':(89,148,65),'leaf_dark':(35,90,44),'sand':(213,190,135),
 'soil':(102,68,43),'glass':(142,195,206),'navy':(27,50,73),'rust':(174,94,58)}
SCALE=8.
class M:
 def __init__(self):self.parts=[]
 def b(self,x,y,z,X,Y,Z,c,faces=None):
  p=[round(float(i),4) for i in (x,y,z)];q=[round(float(i),4) for i in (X,Y,Z)]
  assert all(a<b for a,b in zip(p,q)) and min(p)>=-11.9 and max(q)<=11.9,(p,q)
  assert c in COLORS or c.startswith('sign_'),c
  self.parts.append({'from':p,'to':q,'material':c,**({'faces':faces} if faces else {})});return self
 def post(self,h=2.3,c='metal',w=.10):
  self.b(-w/2,0,-w/2,w/2,h,w/2,c);self.b(-.17,0,-.17,.17,.10,.17,'concrete')
 def slat_bench(self):
  for x in (-.77,.77):
   self.b(x-.08,0,-.28,x+.08,.45,.28,'dark')
   self.b(x-.06,.40,.22,x+.06,.98,.30,'dark')
   self.b(x-.13,.56,-.30,x+.13,.64,.27,'metal')
  for z in (-.27,-.11,.05,.21):self.b(-.92,.43,z,.92,.50,z+.13,'wood')
  for y in (.63,.78,.93):self.b(-.92,y,.24,.92,y+.115,.32,'wood')
 def sign(self,texture,width=1.36):
  self.post(2.46);self.b(-width/2,2.13,-.055,width/2,2.46,.055,'blue')
  self.b(-width/2+.015,2.145,-.057,width/2-.015,2.445,-.055,texture,{'north'})
  self.b(-width/2+.015,2.145,.055,width/2-.015,2.445,.057,texture,{'south'})
 def lamp(self,style):
  h=4.8 if style=='road' else 3.75
  self.post(h,'metal',.12);self.b(-.09,0,-.09,.09,.55,.09,'dark')
  if style=='road':
   self.b(-.07,h-.12,-.78,.07,h,.08,'metal');self.b(-.17,h-.19,-.90,.17,h+.02,-.31,'metal');self.b(-.13,h-.205,-.84,.13,h-.187,-.34,'lamp')
  else:
   self.b(-.24,h-.19,-.24,.24,h,.24,'dark');self.b(-.19,h-.38,-.19,.19,h-.19,.19,'lamp');self.b(-.28,h-.07,-.28,.28,h+.03,.28,'dark')
 def palm(self):
  # Block-scale coconut palm silhouette, an original stylised generic palm.
  for i in range(10):
   y=i*.43;d=.13-.005*i;u=.12*math.sin(i/8)
   self.b(u-d,y,-d,u+d,y+.43,d,'wood' if i%2 else 'wood_dark')
   self.b(u-d-.015,y+.04,-d-.015,u+d+.015,y+.095,d+.015,'wood_dark')
  self.b(-.25,4.23,-.25,.25,4.65,.25,'leaf_dark')
  for i,(dx,dz) in enumerate(((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))):
   L=math.hypot(dx,dz);dx/=L;dz/=L
   for j in range(1,9):
    d=j*.225;x=.10+dx*d;z=dz*d;h=4.64+.35*math.sin(j/8*math.pi)-.70*(j/8)**2;r=.14+.14*math.sin(j/8*math.pi)
    self.b(x-r,h-.07,z-r,x+r,h+.07,z+r,'leaf' if (i+j)%3 else 'leaf_light')
  for x,z in ((.22,.13),(-.19,.17),(.11,-.2)):self.b(x-.09,4.16,z-.09,x+.09,4.34,z+.09,'wood_dark')
 def tree(self):
  self.post(2.8,'wood',.27)
  for y,r in ((2.5,1.22),(3.10,1.42),(3.75,1.05),(4.30,.65)):
   self.b(-r,y,-r,r,y+.65,r,'leaf_dark' if y<3 else 'leaf')
   for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
    x=dx*r*.72;z=dz*r*.72
    self.b(x-r*.33,y+.14,z-r*.33,x+r*.33,y+.70,z+r*.33,'leaf_light' if (dx+dz)>0 else 'leaf')
def build_models():
 g={}
 def add(n,m):g[n]={'parts':m.parts,'scale':SCALE}
 m=M();m.lamp('road');add('road_lamp',m)
 m=M();m.lamp('plaza');add('plaza_lamp',m)
 m=M();m.slat_bench();add('bench',m)
 m=M();m.b(-.21,0,-.22,.21,.08,.22,'concrete');m.b(-.19,.08,-.19,.19,.80,.19,'dark');m.b(-.21,.69,-.21,.21,.81,.21,'green');m.b(-.21,.81,-.21,.21,.86,.21,'metal');m.b(-.125,.50,-.195,.125,.64,-.191,'black');add('waste_bin',m)
 m=M()
 for x in (-.60,0,.60):
  for z in (-.26,.26):m.b(x-.033,0,z-.033,x+.033,.79,z+.033,'zinc')
  m.b(x-.033,.74,-.29,x+.033,.80,.29,'zinc')
 add('bike_rack',m)
 m=M();m.post(2.28);m.b(-.24,1.91,-.055,.24,2.30,.055,'blue');m.b(-.195,1.95,-.060,.195,2.26,-.055,'white');m.b(-.13,2.015,-.062,.13,2.155,-.060,'navy')
 for x in (-.095,.075):m.b(x-.035,1.99,-.064,x+.035,2.025,-.062,'black')
 m.b(-.10,2.085,-.064,.10,2.137,-.062,'glass');add('bus_stop',m)
 m=M()
 for x in (-1.30,1.30):
  for z in (-.54,.54):m.b(x-.055,0,z-.055,x+.055,2.43,z+.055,'zinc')
 m.b(-1.48,2.38,-.76,1.48,2.51,.76,'teal');m.b(-1.44,2.51,-.72,1.44,2.57,.72,'metal');m.b(-1.23,.83,.49,1.23,2.25,.54,'glass')
 for x in (-.95,.95):m.b(x-.05,0,.14,x+.05,.45,.45,'metal')
 m.b(-1.10,.44,.03,1.10,.52,.45,'wood');m.b(-1.10,.61,.41,1.10,.85,.47,'wood');add('bus_shelter',m)
 for active in ('red','amber','green'):
  m=M();m.post(3.35,'metal',.13);m.b(-.19,2.37,-.29,.19,3.31,.04,'black')
  for y,c in ((3.10,'red'),(2.82,'amber'),(2.54,'green')):
   m.b(-.13,y-.10,-.31,.13,y+.10,-.29,c if active==c else 'dark');m.b(-.155,y+.08,-.45,.155,y+.13,-.27,'dark')
  add('signal_'+active,m)
 m=M();m.post(2.28);m.b(-.32,1.78,-.04,.32,2.40,.04,'red');m.b(-.28,1.82,-.044,.28,2.36,-.04,'white');m.b(-.25,1.85,-.046,.25,2.33,-.044,'red');add('stop_post',m)
 m=M();m.post(6.6,'concrete',.22);m.b(-.14,0,-.14,.14,.45,.14,'dark');m.b(-.50,6.12,-.08,.50,6.24,.08,'wood_dark')
 for x in (-.39,0,.39):m.b(x-.055,6.23,-.07,x+.055,6.38,.07,'white')
 add('utility_pole',m)
 m=M()
 # Modest original lattice support; height can be scaled from a mapped height tag.
 for x in (-.70,.70):
  for z in (-.70,.70):
   m.b(x-.06,0,z-.06,x+.06,9.40,z+.06,'metal')
 for h in (1.3,3.4,5.5,7.6,9.1):
  for z in (-.70,.70):m.b(-.76,h,z-.04,.76,h+.10,z+.04,'metal')
  for x in (-.70,.70):m.b(x-.04,h,-.76,x+.04,h+.10,.76,'metal')
 for h in (2.3,4.4,6.5,8.6):m.b(-.10,h,-.76,.10,h+.12,.76,'zinc')
 m.b(-1.55,9.2,-.12,1.55,9.37,.12,'metal')
 for x in (-1.35,0,1.35):m.b(x-.06,9.37,-.08,x+.06,9.60,.08,'white')
 add('utility_tower',m)
 m=M();m.b(-.10,0,-.50,.10,.135,.50,'concrete');add('curb',m)
 m=M();m.palm();add('palm',m)
 m=M();m.tree();add('tropical_tree',m)
 # A flat metre-scale strip model; dynamic scale and yaw match checked road geometry.
 m=M();m.b(-.5,0,-.5,.5,.007,.5,'white');add('road_white',m)
 m=M();m.b(-.5,0,-.5,.5,.007,.5,'yellow');add('road_yellow',m)
 m=M();m.b(-.017,-.017,-.5,.017,.017,.5,'black');add('wire',m)
 return g
def font(n,b=True):
 return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def text_texture(text,style):
 # Handwritten sign appearance is original, use mapped text only, not copied logos.
 bg={'street':'#164b82','business':'#e6dcc3','parking':'#1f5885','stop':'#b6252c'}[style];fg='#ffffff' if style!='business' else '#263e42'
 W,H=(256,128) if style=='stop' else (512,128) if style=='business' else (256,64)
 im=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(im);d.rectangle((2,2,W-3,H-3),outline=fg,width=2)
 text=' '.join(text.split())
 for size in range(int(H*.60),10,-1):
  f=font(size);b=d.textbbox((0,0),text,font=f)
  if b[2]-b[0]<W-15:break
 d.text(((W-(b[2]-b[0]))/2,(H-(b[3]-b[1]))/2-b[1]),text,font=f,fill=fg)
 return im
class Library:
 def __init__(self,root):
  self.root=Path(root);a=self.root/'assets/aracaju';self.tex=a/'textures/item';self.models=a/'models/item';self.items=a/'items'
  for p in (self.tex,self.models,self.items):p.mkdir(parents=True,exist_ok=True)
  self.geo=build_models();self.dynamic={}
  for k,c in COLORS.items():
   rng=random.Random('aracaju-v33-'+k);im=Image.new('RGB',(16,16));vals=[]
   for y in range(16):
    for x in range(16):
     v=rng.randint(-3,3)+(x%5-2 if 'wood' in k else 0);vals.append(tuple(max(0,min(255,i+v)) for i in c))
   im.putdata(vals);im.save(self.tex/f'street33_{k}.png')
  for n,m in self.geo.items():self.store(n,m)
 def store(self,n,m):
  tex={};els=[]
  for p in m['parts']:
   k=p['material'];tex[k]='aracaju:item/street33_'+k;f=p.get('faces',('north','south','east','west','up','down'))
   els.append({'from':[round(8+16*x/SCALE,5) for x in p['from']],'to':[round(8+16*x/SCALE,5) for x in p['to']],'faces':{q:{'texture':'#'+k,'uv':[0,0,16,16]} for q in f}})
  (self.models/f'street33_{n}.json').write_text(json.dumps({'ambientocclusion':False,'textures':tex,'elements':els},separators=(',',':')))
  (self.items/f'street33_{n}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/street33_'+n}},separators=(',',':')))
 def sign(self,text,style):
  n=style+'_'+hashlib.sha256(text.encode()).hexdigest()[:16]
  if n in self.dynamic:return n
  tk='sign_'+n;text_texture(text,style).save(self.tex/f'street33_{tk}.png')
  m=M()
  if style=='business':
   # Wall panel; anchor at centre of board, local front -Z.
   m.b(-.96,-.24,-.042,.96,.24,.04,'cream');m.b(-.945,-.225,-.044,.945,.225,-.042,tk,{'north'})
  elif style=='stop':
   m.post(2.22);m.b(-.20,1.72,-.043,.20,1.81,.043,'red');m.b(-.31,1.81,-.043,.31,2.18,.043,'red');m.b(-.20,2.18,-.043,.20,2.27,.043,'red');m.b(-.295,1.825,-.045,.295,2.165,-.043,tk,{'north'})
  else:m.sign(tk,1.42 if style=='street' else 1.15)
  g={'parts':m.parts,'scale':SCALE,'text':text,'style':style};self.dynamic[n]=g;self.geo[n]=g;self.store(n,g)
  return n
if __name__=='__main__':
 import sys
 l=Library(sys.argv[1]);l.sign('Avenida Beira Mar','street');l.sign('Mercado Municipal','business')
 print('MODELS',len(l.geo),sum(len(m['parts']) for m in l.geo.values()))
