"""Original 1:1 model geometry for street furniture, signals and moving pedestrians."""
from pathlib import Path
import math,json,random
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent
A=P/'resource_overlay/assets/aracaju';T=A/'textures/item';M=A/'models/item';I=A/'items'
for p in (T,M,I):p.mkdir(parents=True,exist_ok=True)
C={'city_pole':(53,63,59),'city_iron':(89,96,98),'city_black':(21,27,29),'city_white':(233,231,211),'city_red_on':(250,41,38),'city_amber_on':(255,185,20),'city_green_on':(42,240,91),'city_red_off':(77,25,26),'city_amber_off':(77,58,18),'city_green_off':(22,61,35),'city_teal':(24,128,134),'city_teal_dark':(13,72,80),'city_glass':(86,139,145),'city_cream':(227,219,192),'city_bench':(141,95,52),'city_skin_a':(174,109,69),'city_skin_b':(220,164,108),'city_skin_c':(107,64,39),'city_hair':(40,28,21),'city_denim':(41,68,99),'city_shorts':(82,91,93),'city_tshirt_white':(239,231,206),'city_tshirt_red':(190,54,55),'city_tshirt_blue':(37,103,159),'city_tshirt_yellow':(229,178,42),'city_tshirt_green':(54,128,91),'city_bag':(151,96,43),'city_shoes':(44,40,36)}
for n,rgb in C.items():
 im=Image.new('RGB',(16,16));rng=random.Random(n);im.putdata([tuple(max(0,min(255,c+rng.choice([-2,-1,0,1,2]))) for c in rgb) for _ in range(256)]);im.save(T/f'{n}.png')
def sign(n,label,bg,fg,size=(256,64)):
 im=Image.new('RGB',size,bg);d=ImageDraw.Draw(im);f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(size[1]*.6));b=d.textbbox((0,0),label,font=f);d.text(((size[0]-b[2]+b[0])/2,(size[1]-b[3]-b[1])/2),label,font=f,fill=fg);im.save(T/f'{n}.png')
sign('city_stop_label','PONTO DE ÔNIBUS',(15,92,104),(247,243,216))
sign('city_stop_arrival','EMBARQUE',(20,124,69),(251,248,203))
sign('city_stop_map','ARACAJU',(233,231,211),(24,77,92))
C.update({'city_stop_label':(15,92,104),'city_stop_arrival':(20,124,69),'city_stop_map':(233,231,211)})
class Model:
 def __init__(self):self.e=[];self.geo=[]
 def b(self,x,y,z,X,Y,Z,mat,faces=None):
  a=[round(8+4*v,3) for v in (x,y,z)];b=[round(8+4*v,3) for v in (X,Y,Z)]
  assert all(q>p for p,q in zip(a,b));assert min(a)>=-16 and max(b)<=32
  f={k:{'texture':'#'+(faces or {}).get(k,mat),'uv':[0,0,16,16]} for k in ('north','south','east','west','up','down')}
  self.e.append({'from':a,'to':b,'faces':f});self.geo.append({'from':[x,y,z],'to':[X,Y,Z],'material':mat})
 def save(self,n):
  textures={k:'aracaju:item/'+k for k in sorted({v['texture'][1:] for e in self.e for v in e['faces'].values()})}
  (M/f'{n}.json').write_text(json.dumps({'ambientocclusion':False,'textures':textures,'elements':self.e},separators=(',',':')))
  (I/f'{n}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/'+n}},separators=(',',':')))
  return self.geo
def signal(color):
 m=Model();b=m.b
 b(-.15,0,-.15,.15,.12,.15,'city_iron');b(-.065,.12,-.065,.065,3.20,.065,'city_pole')
 # four-sided signal housing; each side shows three stacked colored lenses.
 b(-.19,2.4,-.19,.19,3.38,.19,'city_black')
 for k,c in enumerate(('green','amber','red')):
  y=2.57+k*.29;tex=f'city_{c}_'+('on' if c==color else 'off')
  b(-.105,y-.105,-.206,.105,y+.105,-.19,tex)
  b(-.105,y-.105,.19,.105,y+.105,.206,tex)
  b(-.206,y-.105,-.105,-.19,y+.105,.105,tex)
  b(.19,y-.105,-.105,.206,y+.105,.105,tex)
  b(-.165,y+.105,-.25,.165,y+.145,-.19,'city_black');b(-.165,y+.105,.19,.165,y+.145,.25,'city_black')
  b(-.25,y+.105,-.165,-.19,y+.145,.165,'city_black');b(.19,y+.105,-.165,.25,y+.145,.165,'city_black')
 return m
def zebra():
 m=Model()
 for x in [-2.7,-1.8,-.9,0,.9,1.8,2.7]:m.b(x-.26,0,-1.2,x+.26,.018,1.2,'city_white')
 return m
def shelter(arrived,compact=False):
 m=Model();b=m.b;label='city_stop_arrival' if arrived else 'city_stop_label'
 if compact:
  b(-.08,0,-.08,.08,2.4,.08,'city_pole');b(-.34,2.1,-.10,.34,2.60,.1,'city_teal_dark',{'north':label,'south':label})
  b(-.22,1.6,-.13,.22,2.03,-.08,'city_cream',{'north':'city_stop_map'})
  return m
 # slim Brazilian-style sheltered bus stop, 3m wide and 1.4m deep.
 for x in (-1.35,1.35):
  for z in (-.58,.58):b(x-.045,0,z-.045,x+.045,2.27,z+.045,'city_pole')
 b(-1.5,2.25,-.7,1.5,2.39,.7,'city_teal')
 b(-1.5,2.24,-.71,1.5,2.47,-.61,'city_teal_dark',{'north':label})
 b(-1.36,.5,.61,1.36,2.24,.67,'city_glass')
 b(-1.33,.45,.17,1.33,.55,.57,'city_bench');b(-1.28,.55,.51,1.28,1.02,.58,'city_bench')
 for x in (-1.05,1.05):b(x-.05,0,.33,x+.05,.45,.43,'city_iron')
 b(-1.24,1.35,.55,-.66,2.0,.62,'city_cream',{'north':'city_stop_map'})
 return m
def person(style,pose):
 m=Model();b=m.b;skin=('city_skin_a','city_skin_b','city_skin_c','city_skin_a','city_skin_c')[style]
 shirt=('city_tshirt_white','city_tshirt_red','city_tshirt_blue','city_tshirt_yellow','city_tshirt_green')[style]
 pants='city_denim' if style%2==0 else 'city_shorts'
 # Model front -Z, adult 1.76 metres tall, articulated arms and feet.
 b(-.225,.83,-.12,.225,1.35,.12,shirt);b(-.09,1.34,-.085,.09,1.42,.085,skin)
 b(-.15,1.40,-.145,.15,1.72,.145,skin);b(-.16,1.66,-.155,.16,1.78,.155,'city_hair')
 b(-.155,1.53,.10,.155,1.68,.16,'city_hair')
 for x in (-.065,.065):b(x-.018,1.58,-.151,x+.018,1.615,-.145,'city_black')
 for side in (-1,1):
  z=0.075*side*(1 if pose==0 else -1)
  x=side*.12;b(x-.092,.42,z-.075,x+.092,.84,z+.075,pants)
  b(x-.077,.10,z-.08,x+.077,.45,z+.08,pants if style%2==0 else skin)
  b(x-.09,.02,z-.14,x+.09,.15,z+.07,'city_shoes')
  x=side*.29;b(x-.06,1.14,-z-.06,x+.06,1.34,-z+.06,shirt)
  b(x-.053,.80,-z-.052,x+.053,1.15,-z+.052,skin)
 if style in (1,3):b(.15,.80,.11,.32,1.15,.26,'city_bag')
 return m
G={}
for c in ('green','amber','red'):G['signal_'+c]=signal(c).save('city_signal_'+c)
G['zebra']=zebra().save('city_zebra')
for n in ('shelter','pole'):
 for arrived in (False,True):G[f'{n}_{int(arrived)}']=shelter(arrived,n=='pole').save(f'city_{n}_{int(arrived)}')
for style in range(5):
 for pose in range(2):G[f'person_{style}_{pose}']=person(style,pose).save(f'city_person_{style}_{pose}')
(P/'model_geometry.json').write_text(json.dumps(G,separators=(',',':')))
(P/'model_colors.json').write_text(json.dumps(C))
print('models',len(G),'cuboids',sum(len(g) for g in G.values()))
