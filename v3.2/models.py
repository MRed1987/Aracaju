"""Original 1:1 cuboid furniture. Each suite is a single vanilla item display.
Coordinate units are metres, local back +Z; one/two reserved cells, 2m headroom.
"""
from pathlib import Path
import math,json,random
import numpy as np
from PIL import Image,ImageDraw
COLORS={
 'wood':(118,78,48),'wood_light':(186,142,92),'wood_dark':(66,43,30),'wood_honey':(162,115,70),
 'cream':(232,222,200),'white':(239,239,229),'linen':(213,205,186),'teal':(36,124,122),'seafoam':(116,172,157),
 'indigo':(52,80,113),'ochre':(207,151,62),'rust':(173,78,51),'rose':(194,118,113),'olive':(112,132,73),
 'leaf':(65,118,70),'leaf_light':(105,157,83),'soil':(102,68,43),'clay':(175,99,70),
 'steel':(160,168,173),'chrome':(201,210,212),'black':(34,40,44),'dark_glass':(47,74,87),'glass':(142,195,206),
 'stone':(178,181,173),'slate':(80,92,95),'paper':(237,229,202),'board':(42,85,72),'orange':(232,142,47),
 'red':(195,57,51),'yellow':(232,199,61),'green':(91,148,69),'blue':(56,112,171),'purple':(127,76,144),
 'bread':(203,150,82),'coffee':(91,54,34),'rubber':(56,58,56),'navy':(43,58,75),'pink':(215,160,169)}
class M:
 def __init__(self,width=2):self.width=width;self.parts=[]
 def b(self,x,y,z,X,Y,Z,c):
  p=[round(float(i),4) for i in [x,y,z]];q=[round(float(i),4) for i in [X,Y,Z]]
  assert c in COLORS and all(b>a for a,b in zip(p,q)),(p,q,c)
  assert p[0]>=-self.width/2+.025 and q[0]<=self.width/2-.025 and p[2]>=-.475 and q[2]<=.475 and p[1]>=0 and q[1]<=1.95,(p,q,c,self.width)
  self.parts.append({'from':p,'to':q,'material':c});return self
 def base(self,x,z,w,d,h=.12,c='wood_dark'):
  for u in (-w/2+.04,w/2-.04):
   for v in (-d/2+.04,d/2-.04):self.b(x+u-.035,.008,z+v-.035,x+u+.035,h,z+v+.035,c)
 def plant(self,x,y,z,r=.11):
  self.b(x-r,y,z-r,x+r,y+.12,z+r,'clay');self.b(x-r*.86,y+.12,z-r*.86,x+r*.86,y+.145,z+r*.86,'soil')
  self.b(x-.023,y+.145,z-.023,x+.023,y+.36,z+.023,'leaf')
  self.b(x-r*1.35,y+.245,z-r*.50,x+r*.2,y+.34,z+r*.50,'leaf_light')
  self.b(x-r*.3,y+.30,z-r*1.1,x+r*.75,y+.40,z+r*.25,'leaf')
  self.b(x-r*.35,y+.39,z-r*.4,x+r*.4,y+.52,z+r*.65,'leaf_light')
 def screen(self,x,y,z,w=.38):
  self.b(x-.035,y,z-.025,x+.035,y+.14,z+.025,'black')
  self.b(x-w/2,y+.12,z-.04,x+w/2,y+.39,z+.015,'black');self.b(x-w/2+.025,y+.145,z-.046,x+w/2-.025,y+.365,z-.039,'dark_glass')
  self.b(x-.16,y+.012,z-.24,x+.16,y+.035,z-.13,'slate')
 def cup(self,x,y,z,c='white'):
  self.b(x-.038,y,z-.038,x+.038,y+.087,z+.038,c);self.b(x-.028,y+.087,z-.028,x+.028,y+.092,z+.028,'coffee')
 def books(self,x,y,z,count=5,step=.115):
  colors=['indigo','ochre','rust','teal','linen','olive','purple']
  for i in range(count):
   h=.19+.05*(i%3);u=x+i*step
   self.b(u,y,z,u+step*.79,y+h,z+.19,colors[i%len(colors)])
   self.b(u+.018,y+.035,z-.004,u+step*.65,y+.06,z+.002,'paper')
 def products(self,x,y,z,count=5,step=.14):
  colors=['red','yellow','green','indigo','cream','orange']
  for i in range(count):
   u=x+i*step;h=.13+(i%3)*.035
   self.b(u,y,z,u+.095,y+h,z+.10,colors[i%len(colors)])
   self.b(u+.008,y+.045,z-.006,u+.087,y+.09,z+.001,'paper')
   self.b(u+.017,y+h,z+.017,u+.078,y+h+.036,z+.083,'white')
 def cabinet(self,x,z,w,d,h,c='wood_light',top='stone'):
  self.base(x,z,w,d,.10)
  self.b(x-w/2,.10,z-d/2,x+w/2,h-.055,z+d/2,c)
  count=max(1,round(w/.42))
  for i in range(count):
   a=x-w/2+i*w/count+.016;b=x-w/2+(i+1)*w/count-.016
   self.b(a,.125,z-d/2-.012,b,h-.085,z-d/2+.005,'wood_honey' if c in ('wood','wood_light') else c)
   self.b(b-.09,h-.23,z-d/2-.027,b-.025,h-.20,z-d/2-.011,'chrome')
  self.b(x-w/2-.01,h-.055,z-d/2-.01,x+w/2+.01,h,z+d/2+.01,top)
 def shelf(self,x,z,w,h,products=False):
  self.b(x-w/2,.06,z-.19,x-w/2+.055,h,z+.19,'wood_dark');self.b(x+w/2-.055,.06,z-.19,x+w/2,h,z+.19,'wood_dark')
  self.b(x-w/2,.06,z+.16,x+w/2,h,z+.20,'wood_light')
  for y in np.linspace(.10,h-.06,5):
   self.b(x-w/2+.03,float(y),z-.19,x+w/2-.03,float(y)+.045,z+.17,'wood_honey')
   if y<h-.30:
    count=max(2,int((w-.16)/.14));start=x-w/2+.08
    if products:self.products(start,float(y)+.046,z-.14,count,.14)
    else:self.books(start,float(y)+.046,z-.12,count,.14)
 def sofa(self,x,z,w,c='teal',depth=.63):
  self.base(x,z,w,depth,.12);self.b(x-w/2,.12,z-depth/2,x+w/2,.43,z+depth/2,c)
  self.b(x-w/2,.43,z+depth/2-.13,x+w/2,.95,z+depth/2,c)
  for u in (-w/2,w/2-.11):self.b(x+u,.43,z-depth/2,x+u+.11,.65,z+depth/2,c)
  mid=w/2-.12
  for i in range(2):
   a=x-mid+i*mid;self.b(a,.42,z-depth/2+.03,a+mid-.018,.53,z+depth/2-.14,'seafoam' if c=='teal' else 'linen')
  for i,u in enumerate((-w*.22,w*.22)):
   self.b(x+u-.105,.53,z+depth/2-.23,x+u+.105,.77,z+depth/2-.12,'ochre' if i==0 else 'cream')
 def bed(self,c='teal'):
  # A single/twin bed along the wall: 1.82m long, 0.88m deep.
  self.base(0,0,1.81,.85,.16);self.b(-.91,.16,-.425,.91,.33,.425,'wood')
  self.b(-.87,.33,-.40,.87,.51,.40,'white');self.b(-.95,.32,-.44,-.84,.93,.44,'wood_dark')
  self.b(-.79,.51,-.28,-.45,.625,.28,'cream');self.b(-.38,.51,-.40,.85,.59,.40,c)
  self.b(-.40,.59,-.40,-.28,.615,.40,'linen');self.b(.55,.59,-.4,.74,.62,.40,'indigo' if c=='teal' else 'seafoam')
 def desk(self,x=0,z=.10,w=1.73,monitor=True,school=False):
  self.base(x,z,w,.53,.73,'steel' if school else 'wood_dark');self.b(x-w/2,.73,z-.265,x+w/2,.795,z+.265,'wood_light')
  if monitor:self.screen(x-.32,.795,z+.035,.44)
  else:
   self.b(x-.56,.795,z-.13,x-.20,.84,z+.10,'paper');self.b(x+.12,.795,z-.10,x+.16,.815,z+.10,'indigo')
  self.b(x+w/2-.32,.14,z-.24,x+w/2-.05,.70,z+.24,'wood_honey')
  self.b(x+w/2-.27,.59,z-.26,x+w/2-.09,.615,z-.24,'chrome')
  self.cup(x+.26,.795,z+.02)
  # Chair tucked under the leading edge, stays inside reserved cells.
  self.base(x-.18,z-.34,.38,.22,.38,'steel');self.b(x-.38,.38,z-.43,x+.02,.46,z-.22,'navy')
  self.b(x-.38,.46,z-.43,x+.02,.85,z-.36,'navy')
 def table(self,x,z,w,d,y=.73,c='wood_light'):
  self.base(x,z,w,d,y,'wood_dark');self.b(x-w/2,y,z-d/2,x+w/2,y+.07,z+d/2,c)
 def booth(self):
  self.sofa(-.42,.19,.95,'teal',.49);self.table(.47,-.02,.68,.69,.74,'wood_light')
  self.cup(.38,.81,.00);self.b(.56,.81,-.15,.76,.835,.07,'white');self.b(.59,.835,-.11,.73,.85,.035,'bread')

def build_models():
 g={}
 def add(n,m):g[n]={'span':m.width,'parts':m.parts}
 m=M();m.sofa(-.16,.035,1.46);m.table(.77,.15,.37,.38,.43);m.plant(.77,.50,.15,.075);add('home_lounge',m)
 m=M();m.bed('teal');add('home_bed',m)
 m=M();m.cabinet(0,.05,1.84,.75,.88,'wood_light','cream')
 # Worktop with inset-looking basin, metallic tap and inset hob.
 m.b(-.82,.88,-.25,-.25,.913,.25,'steel');m.b(-.74,.913,-.17,-.33,.931,.17,'dark_glass');m.b(-.54,.913,.29,-.49,1.15,.34,'chrome');m.b(-.54,1.12,.11,-.49,1.17,.34,'chrome')
 m.b(.18,.88,-.23,.81,.905,.26,'black')
 for x in (.31,.65):
  for z in (-.11,.14):m.b(x-.08,.905,z-.075,x+.08,.923,z+.075,'slate')
 m.b(-.15,.88,.25,.06,.925,.38,'wood_dark');add('home_kitchen',m)
 m=M();m.table(0,-.045,1.56,.68,.73)
 for x in (-.43,.43):
  m.b(x-.15,.80,-.13,x+.15,.823,.14,'white');m.b(x-.06,.823,-.06,x+.07,.84,.05,'bread');m.cup(x+.22,.80,.15)
 m.b(-.09,.80,.21,.09,.96,.35,'clay');m.b(-.06,.96,.24,.06,1.13,.32,'leaf');add('home_dining',m)
 m=M();m.cabinet(0,.08,1.8,.66,.68,'wood_light','wood_dark');m.screen(-.28,.68,.18,.84);m.plant(.68,.68,.16,.13);add('home_storage',m)
 m=M();m.bed('rose');add('hotel_bed',m)
 m=M();m.desk();m.b(.50,.80,.13,.79,1.02,.35,'navy');m.b(.57,1.02,.16,.71,1.06,.25,'black');add('hotel_desk',m)
 m=M();m.cabinet(0,.075,1.84,.72,1.04,'wood_light','cream');m.screen(-.48,1.04,.18,.35);m.plant(.67,1.04,.16,.10);m.b(.10,1.04,-.18,.40,1.085,.06,'paper');add('hotel_reception',m)
 m=M();m.booth();add('restaurant_booth',m)
 m=M();m.cabinet(0,.06,1.84,.74,.91,'wood_dark','cream');m.b(-.81,.91,.08,-.28,1.38,.38,'steel');m.b(-.79,1.07,-.04,-.30,1.30,.09,'dark_glass')
 for u in (-.12,.10,.32):m.cup(u,.91,.1)
 m.b(.55,.91,-.21,.85,.96,.10,'paper');add('restaurant_counter',m)
 m=M();m.shelf(0,.17,1.88,1.86,True);add('retail_shelf',m)
 m=M();m.cabinet(0,.07,1.84,.70,.95,'cream','wood_dark');m.screen(.36,.95,.15,.34);m.b(-.68,.95,-.20,-.26,1.025,.14,'paper');m.cup(.71,.95,.15);add('retail_counter',m)
 m=M();m.table(0,.07,1.84,.70,.62,'wood_dark')
 for j in range(3):
  x=-.61+j*.61;m.b(x-.27,.69,-.26,x+.27,.83,.37,'wood_light')
  for a in range(3):
   for z in (-.16,.06,.26):
    u=x-.17+a*.17;m.b(u-.058,.83,z-.056,u+.058,.95,z+.056,['red','yellow','green'][j]);m.b(u-.016,.95,z-.015,u+.016,.975,z+.015,'leaf')
 add('market_produce',m)
 m=M();m.shelf(0,.17,1.86,1.84,True);add('market_pantry',m)
 m=M()
 for x in (-.86,.86):m.b(x-.035,.05,.22,x+.035,1.87,.29,'steel');m.b(x-.08,.02,-.31,x+.08,.07,.37,'steel')
 m.b(-.89,1.75,.22,.89,1.80,.29,'chrome')
 for i,x in enumerate(np.linspace(-.71,.71,7)):
  x=float(x);c=['white','teal','rose','indigo','ochre','linen','olive'][i];m.b(x-.014,1.66,.15,x+.014,1.77,.27,'chrome');m.b(x-.065,.88,-.14,x+.065,1.66,.29,c);m.b(x-.078,1.32,-.22,x+.078,1.57,-.13,c)
 add('clothes_rack',m)
 m=M();m.desk();add('office_desk',m)
 m=M();m.shelf(0,.17,1.86,1.84);add('office_bookcase',m)
 m=M();m.desk(0,.10,1.72,False,True);add('school_desk',m)
 m=M();m.b(-.93,.78,.28,.93,1.87,.36,'wood_dark');m.b(-.87,.85,.235,.87,1.80,.287,'board')
 for x,w in [(-.72,.38),(-.21,.50),(.40,.27)]:m.b(x,1.52,.23,x+w,1.55,.236,'cream')
 m.b(-.9,.75,.14,.9,.80,.39,'wood_honey');m.b(-.72,.8,.18,-.56,.824,.24,'white');add('school_board',m)
 m=M();m.sofa(-.10,.10,1.55,'indigo',.56);m.plant(.77,.02,.22,.11);add('clinic_waiting',m)
 m=M();m.cabinet(0,.055,1.82,.70,1.02,'white','slate');m.screen(-.44,1.02,.16,.40);m.b(.40,1.02,-.12,.83,1.105,.13,'paper');add('clinic_reception',m)
 m=M();m.base(0,.07,1.86,.72,.44,'wood_dark');m.b(-.91,.43,-.29,.91,.54,.35,'wood_honey');m.b(-.91,.54,.25,.91,1.08,.40,'wood_dark');m.b(-.85,.67,.23,.85,1.04,.27,'wood_light');add('church_pew',m)
 m=M();m.base(0,.07,1.72,.60,.44,'steel');m.b(-.86,.44,-.23,.86,.54,.37,'navy');m.b(.48,.54,-.15,.75,.60,.25,'linen');add('gym_bench',m)
 m=M();m.b(-.86,.06,.0,.86,.18,.35,'steel')
 for i,x in enumerate((-.68,-.34,0,.34,.68)):
  y=.18+.07*(i%3);m.b(x-.12,y,-.18,x+.12,y+.23,.19,'rubber');m.b(x-.148,y+.07,-.06,x+.148,y+.16,.06,'chrome')
 add('gym_equipment',m)
 m=M();m.table(0,.03,1.83,.74,.85,'wood_honey');m.b(-.8,.92,-.27,-.28,1.07,.15,'steel');m.b(-.22,.92,-.22,.04,1.04,.15,'black')
 for x in (.19,.42,.65):m.b(x,.92,.16,x+.11,1.42,.25,'steel');m.b(x-.025,1.35,.135,x+.14,1.43,.29,'orange')
 add('workbench',m)
 m=M();m.sofa(-.06,.04,1.64,'indigo',.60);add('civic_waiting',m)
 m=M();m.cabinet(0,.04,1.84,.73,1.05,'wood_light','stone');m.screen(.47,1.05,.17,.37);m.b(-.82,1.05,-.2,-.25,1.085,.13,'paper');add('civic_counter',m)
 m=M();m.shelf(0,.17,1.88,1.87);add('library_shelf',m)
 m=M();m.desk(0,.10,1.74,False);add('library_reading',m)
 m=M(1);m.cabinet(0,.11,.86,.65,.76,'wood_light','cream');m.plant(.23,.76,.19,.095);m.books(-.34,.76,.07,2,.14);add('compact_home',m)
 m=M(1);m.shelf(0,.17,.88,1.65,True);add('compact_shelf',m)
 m=M(1);m.table(0,.10,.87,.63,.74);m.screen(0,.81,.15,.35);add('compact_desk',m)
 m=M(1);m.sofa(0,.06,.88,'teal',.62);add('compact_seat',m)
 return g
def save(root):
 root=Path(root);a=root/'assets/aracaju';t=a/'textures/item';m=a/'models/item';i=a/'items'
 for p in (t,m,i):p.mkdir(parents=True,exist_ok=True)
 for name,c in COLORS.items():
  rng=random.Random('interior-v32-'+name);im=Image.new('RGB',(16,16));pixels=[]
  for y in range(16):
   for x in range(16):
    grain=((x*7+y*3)%11-5)*.8 if 'wood' in name else 0
    v=grain+rng.randint(-3,3);pixels.append(tuple(max(0,min(255,round(k+v))) for k in c))
  im.putdata(pixels);im.save(t/f'interior32_{name}.png')
 geo=build_models()
 for n,d in geo.items():
  name='interior32_'+n;els=[];tex={}
  for p in d['parts']:
   k=p['material'];tex[k]='aracaju:item/interior32_'+k
   els.append({'from':[round(8+4*x,4) for x in p['from']],'to':[round(8+4*x,4) for x in p['to']],'faces':{f:{'texture':'#'+k,'uv':[0,0,16,16]} for f in ('north','south','east','west','up','down')}})
  (m/f'{name}.json').write_text(json.dumps({'ambientocclusion':False,'textures':tex,'elements':els},separators=(',',':')))
  (i/f'{name}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/'+name}},separators=(',',':')))
 return geo
if __name__=='__main__':
 import sys
 d=save(sys.argv[1]);print('MODELS',len(d),'cuboids',sum(len(x['parts']) for x in d.values()))
