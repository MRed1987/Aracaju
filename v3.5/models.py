"""Original 1:1 landscape geometry. Dimensions in metres, local front -Z."""
import importlib.util,math,json,random
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('street35_models',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'models.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
COLORS=old.COLORS.copy();COLORS.update({'bark':(102,78,59),'bark_light':(161,136,100),'bark_dark':(74,58,43),'olive':(92,128,65),'bright_leaf':(115,167,71),'dark_leaf':(32,87,46),'pink':(218,82,136),'scarlet':(199,55,49),'cream_flower':(250,230,174),'purple':(167,103,181),'gold_leaf':(174,184,80),'net':(218,220,210),'paint':(242,240,221),'orange':(232,133,47),'mud':(105,83,60),'sedge':(121,155,72),'bamboo':(140,167,83)})
old.COLORS.update(COLORS);M=old.M;SCALE=8.
def blade(m,x,z,h,theta,b=.12,y=0,c='leaf'):
 # Thin stepped foliage silhouette with a broad middle and tapered tip.
 for j in range(6):
  u=(j+.5)/6;r=.04+(b-.04)*math.sin(u*math.pi);dx=math.cos(theta)*u*u*h*.54;dz=math.sin(theta)*u*u*h*.54
  m.b(x+dx-r,y+j*h/6,z+dz-r,x+dx+r,y+(j+1)*h/6+.012,z+dz+r,c if j%3 else 'leaf_light')
def shrub(m,rng,flowers=False,scrub=False):
 for i in range(6):
  t=math.tau*i/6;r=.33+rng.random()*.15;x=math.cos(t)*r;z=math.sin(t)*r;h=.55+rng.random()*.38
  m.b(x-.07,0,z-.07,x+.07,h*.75,z+.07,'bark')
  for j in range(3):
   a=h*.30+j*h*.22;rr=(.32,.37,.24)[j]
   m.b(x-rr,a,z-rr,x+rr,a+.24,z+rr,'olive' if scrub else ('leaf','leaf_light','dark_leaf')[(j+i)%3])
  if flowers:
   for j in range(3):
    a=t+j*2.1;u=x+.18*math.cos(a);v=z+.18*math.sin(a);m.b(u-.075,h+.05,v-.075,u+.075,h+.16,v+.075,('pink','scarlet','cream_flower','purple')[(i+j)%4])
def tree(m,rng,style):
 h=3.8 if style=='coastal' else 4.65
 for i in range(9):
  r=.22-(i*.009);x=.12*math.sin(i/8);m.b(x-r,i*h/9,-r,x+r,(i+1)*h/9,r,'bark' if i%2 else 'bark_light')
 # Multiple crown clusters; non-repeating canopy silhouette.
 for i in range(9):
  a=math.tau*i/9;d=1.05+(.3*rng.random());x=math.cos(a)*d;z=math.sin(a)*d;yy=h-.6+rng.random()*.6
  for j in range(3):
   u=(j+1)/3;xx=x*u;zz=z*u;r=.075
   m.b(xx-r,h-.9+u*.44,zz-r,xx+r,h-.70+u*.44,zz+r,'bark_dark')
  for j,(r,hh) in enumerate(((.70,.47),(.87,.64),(.55,.45))):
   q=yy+j*.43;m.b(x-r,q,z-r,x+r,q+hh,z+r,('dark_leaf','olive','leaf_light')[(i+j)%3])
 for j,r in enumerate((.95,1.05,.72)):m.b(-r,h-.1+j*.48,-r,r,h+.52+j*.48,r,('dark_leaf','leaf','bright_leaf')[j])
def goal(w,h,depth):
 m=M();r=.045 if w<5 else .06
 for x in (-w/2,w/2):
  m.b(x-r,0,-r,x+r,h+r,r,'white');m.b(x-r,0,-r,x+r,.08,depth+.045,'white');m.b(x-r,0,depth-.04,x+r,h*.65,depth+.04,'zinc')
 m.b(-w/2-r,h-r,-r,w/2+r,h+r,r,'white')
 m.b(-w/2,0,depth-.04,w/2,.055,depth+.04,'white')
 # Mesh struts, kept fine and airy instead of solid glass.
 for x in [i*w/max(6,round(w/.31))-w/2 for i in range(1,max(6,round(w/.31)))]:
  m.b(x-.009,0,depth-.035,x+.009,h*.65,depth-.016,'net')
  m.b(x-.009,h-.025,.02,x+.009,h-.009,depth,'net')
 for j in range(1,max(4,round(h/.27))):
  y=j*h*.65/max(4,round(h/.27));m.b(-w/2,y-.009,depth-.035,w/2,y+.009,depth-.016,'net')
 for z in [.15+i*.26 for i in range(max(1,round(depth/.26)))]:
  if z<depth:m.b(-w/2,h-.025,z-.009,w/2,h-.009,z+.009,'net')
 return m
def court(sport):
 # One model per court, x/z scaling matches the mapped oriented bounding rectangle.
 # Divide thin stripes into small components for precise collision testing.
 m=M();t=.0015;yy=.008
 def rect(x,z,X,Z,c='paint'):
  nx=max(1,math.ceil((X-x)/.045));nz=max(1,math.ceil((Z-z)/.045))
  for i in range(nx):
   for j in range(nz):
    a=x+(X-x)*i/nx;b=z+(Z-z)*j/nz;m.b(a,0,b,x+(X-x)*(i+1)/nx,yy,z+(Z-z)*(j+1)/nz,c)
 def ln(x,z,X,Z):
  rect(min(x,X)-t/2,min(z,Z)-t/2,max(x,X)+t/2,max(z,Z)+t/2)
 def outline(x,z,X,Z):
  ln(x,z,X,z);ln(x,Z,X,Z);ln(x,z,x,Z);ln(X,z,X,Z)
 def ellipse(cx,cz,rx,rz,a=0,b=math.tau):
  for i in range(100):
   u=a+(b-a)*i/100;x=cx+math.cos(u)*rx;z=cz+math.sin(u)*rz;rect(x-t/2,z-t/2,x+t/2,z+t/2)
 outline(-.5,-.5,.5,.5);ln(-.5,0,.5,0)
 if sport in ('soccer','futsal'):
  ellipse(0,0,.143,.092)
  for s in (-1,1):
   if sport=='soccer':
    ln(-.29,s*.5,-.29,s*.335);ln(.29,s*.5,.29,s*.335);ln(-.29,s*.335,.29,s*.335);ln(-.143,s*.5,-.143,s*.445);ln(.143,s*.5,.143,s*.445);ln(-.143,s*.445,.143,s*.445)
   else:ellipse(0,s*.5,.27,.15,0 if s<0 else math.pi,math.pi if s<0 else math.tau)
   rect(-.002,s*.38-.002,.002,s*.38+.002)
 elif sport=='basketball':
  ellipse(0,0,.12,.064)
  for s in (-1,1):
   for x in (-.165,.165):ln(x,s*.5,x,s*.28)
   ln(-.165,s*.28,.165,s*.28);ellipse(0,s*.28,.12,.064)
   ellipse(0,s*.46,.43,.24,0 if s<0 else math.pi,math.pi if s<0 else math.tau)
 elif sport=='tennis':
  ln(-.37,-.5,-.37,.5);ln(.37,-.5,.37,.5);ln(-.37,-.27,.37,-.27);ln(-.37,.27,.37,.27);ln(0,-.27,0,.27)
 elif sport in ('volleyball','beachvolleyball'):
  ln(-.5,-.165,.5,-.165);ln(-.5,.165,.5,.165)
 return m
def models():
 g={}
 def add(n,m):g[n]={'parts':m.parts,'scale':SCALE}
 for style in ('park_canopy','coastal_canopy'):
  m=M();tree(m,random.Random(style),'coastal' if style.startswith('coastal') else 'park');add(style,m)
 for n,h in (('coconut_palm',4.4),('young_palm',2.45)):
  m=M()
  for i in range(10):
   rr=.125-.004*i;x=.15*math.sin(i/9);y=h*i/10;m.b(x-rr,y,-rr,x+rr,y+h/10,rr,'bark_light');m.b(x-rr-.012,y+.03,-rr-.012,x+rr+.012,y+.075,rr+.012,'bark_dark')
  for i in range(9):
   t=math.tau*i/9
   for j in range(10):
    u=j/9;r=(1.8 if h>4 else 1.3)*u;x=.15+r*math.cos(t);z=r*math.sin(t);yy=h+.31*math.sin(u*math.pi)-.68*u*u;rr=.13+.135*math.sin(u*math.pi)
    m.b(x-rr,yy-.06,z-rr,x+rr,yy+.06,z+rr,('leaf','leaf_light','dark_leaf')[(i+j)%3])
  m.b(-.14,h-.12,-.16,.30,h+.17,.16,'leaf_dark');add(n,m)
 for name,fl,scr in [('flowering_shrub',True,False),('coastal_scrub',False,True),('tropical_shrub',False,False)]:
  m=M();shrub(m,random.Random(name),fl,scr);add(name,m)
 for name,h in [('sedge_clump',.76),('restinga_grass',.48),('bromeliad',.62),('fern_clump',.74)]:
  m=M()
  for i in range(9):
   a=math.tau*i/9;blade(m,.07*math.cos(a),.07*math.sin(a),h*(.76+(i%3)*.10),a,.09 if name!='bromeliad' else .17,c='sedge' if name in ('sedge_clump','restinga_grass') else 'leaf')
  if name=='bromeliad':m.b(-.065,.36,-.065,.065,.75,.065,'scarlet')
  add(name,m)
 for name in ('mangrove_bank','mangrove_shallows'):
  m=M();depth=.84 if name.endswith('shallows') else 0
  # Visible stilt roots with stepwise taper, no alteration of the water blocks.
  for i in range(8):
   a=math.tau*i/8
   for j in range(7):
    u=j/6;rr=1.10*(1-u)**1.25;x=math.cos(a)*rr;z=math.sin(a)*rr;y=-depth+u*(1.72+depth);w=.10+.045*u
    m.b(x-w,y,z-w,x+w,y+.27+depth/6,z+w,'bark_dark' if j%2 else 'bark')
  m.b(-.19,.7,-.19,.19,3.55,.19,'bark');m.b(-.17,2.4,-.17,.17,3.65,.17,'bark_light')
  for i in range(8):
   a=math.tau*i/8;x=math.cos(a)*.95;z=math.sin(a)*.95
   for j,(r,h) in enumerate(((.69,.55),(.78,.58),(.48,.43))):
    y=2.7+j*.42+(i%3)*.10;m.b(x-r,y,z-r,x+r,y+h,z+r,('dark_leaf','leaf','olive')[(i+j)%3])
  m.b(-.8,3.5,-.8,.8,4.35,.8,'bright_leaf');add(name,m)
 m=M()
 for x in (-.68,.68):
  m.b(x-.08,0,-.50,x+.08,.72,.50,'wood_dark')
  m.b(x-.10,.40,-.76,x+.10,.49,.76,'wood_dark')
 for z in (-.30,-.10,.10,.30):m.b(-.95,.71,z-.09,.95,.79,z+.09,'wood')
 for z in (-.65,.65):
  for j in (-.11,.11):m.b(-.92,.45,z+j-.10,.92,.52,z+j+.10,'wood')
 add('picnic_table',m)
 m=M()
 for x in (-1.0,1.0):m.b(x-.06,0,-.04,x+.06,2.15,.04,'iron' if 'iron' in COLORS else 'dark')
 m.b(-1.06,2.05,-.05,1.06,2.15,.05,'yellow')
 for x in (-.53,.53):
  for u in (-.18,.18):m.b(x+u-.014,.62,-.018,x+u+.014,2.05,.018,'zinc')
  m.b(x-.24,.54,-.14,x+.24,.62,.14,'blue')
 add('play_swing',m)
 m=M();m.b(-.38,0,.55,.38,1.1,.64,'blue')
 for j in range(7):
  y=1.1-j*.15;z=.48-j*.22;m.b(-.34,y,z,.34,y+.09,z+.24,'yellow');m.b(-.42,y,z,-.34,y+.12,z+.24,'red');m.b(.34,y,z,.42,y+.12,z+.24,'red')
 for x in (-.31,.31):m.b(x-.03,0,.56,x+.03,1.25,.62,'metal')
 for j in range(6):m.b(-.33,.18+j*.18,.55,.33,.23+j*.18,.60,'zinc')
 add('play_slide',m)
 m=M()
 for x in (-.78,.78):
  m.b(x-.065,0,-.065,x+.065,2.18,.065,'blue')
 m.b(-.83,2.11,-.055,.83,2.22,.055,'metal');add('fitness_pullup',m)
 for name,w,h,d in [('goal_full',7.32,2.44,1.55),('goal_small',4.0,2.0,1.15),('goal_futsal',3.0,2.0,1.0)]:add(name,goal(w,h,d))
 m=M();m.b(-.08,0,.40,.08,2.90,.56,'metal');m.b(-.06,2.80,-.50,.06,2.92,.48,'metal');m.b(-.90,2.45,-.58,.90,3.50,-.51,'white')
 m.b(-.33,2.72,-.61,.33,3.12,-.58,'orange')
 for i in range(16):
  a=math.tau*i/16;x=math.cos(a)*.225;z=-.82+math.sin(a)*.225;m.b(x-.029,2.99,z-.029,x+.029,3.05,z+.029,'orange')
  m.b(x*.84-.01,2.71,-.82+math.sin(a)*.19-.01,x*.84+.01,3.0,-.82+math.sin(a)*.19+.01,'net')
 add('basket_hoop',m)
 for n,h in [('volleyball_net',2.43),('tennis_net',.93),('beachvolley_net',2.43)]:
  m=M()
  # Normalize width to 1 m, then scale only X to actual playing width.
  for x in (-.5,.5):m.b(x-.003,0,-.035,x+.003,h+.03,.035,'blue')
  m.b(-.5,h-.05,-.018,.5,h+.015,.018,'white')
  low=max(.05,h-.95)
  for i in range(1,40):
   x=i/40-.5;m.b(x-.0009,low,-.009,x+.0009,h-.05,.009,'net')
  for j in range(1,7):
   y=low+(h-low)*j/7;m.b(-.5,y-.009,-.009,.5,y+.009,.009,'net')
  add(n,m)
 for k in ('soccer','futsal','basketball','tennis','volleyball','beachvolleyball'):add('lines_'+k,court(k))
 return g
class Library:
 def __init__(self,root):
  a=Path(root)/'assets/aracaju';self.tex=a/'textures/item';self.models=a/'models/item';self.items=a/'items'
  for p in (self.tex,self.models,self.items):p.mkdir(parents=True,exist_ok=True)
  self.geo=models()
  for k,c in COLORS.items():
   rng=random.Random('aracaju-v35-'+k);im=Image.new('RGB',(16,16));vals=[]
   for y in range(16):
    for x in range(16):
     v=rng.randint(-6,6)+(x%4-2 if 'bark' in k else 0);vals.append(tuple(max(0,min(255,i+v)) for i in c))
   im.putdata(vals);im.save(self.tex/f'landscape35_{k}.png')
  for n,m in self.geo.items():
   tex={};els=[]
   for p in m['parts']:
    k=p['material'];tex[k]='aracaju:item/landscape35_'+k
    els.append({'from':[round(8+16*x/SCALE,6) for x in p['from']],'to':[round(8+16*x/SCALE,6) for x in p['to']],'faces':{q:{'texture':'#'+k,'uv':[0,0,16,16]} for q in ('north','south','east','west','up','down')}})
   (self.models/f'landscape35_{n}.json').write_text(json.dumps({'ambientocclusion':False,'textures':tex,'elements':els},separators=(',',':')))
   (self.items/f'landscape35_{n}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/landscape35_'+n}},separators=(',',':')))
