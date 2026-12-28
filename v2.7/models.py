"""Original 1:1 coastal and São João geometry. All models/texture art is authored here."""
from pathlib import Path
import math, json, random
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent
PAL={'wood':(119,78,43),'woodlight':(191,142,75),'white':(241,238,218),'cream':(230,216,175),'black':(34,40,44),'rubber':(27,30,31),'steel':(155,164,162),'yellow':(249,194,41),'coral':(221,61,57),'teal':(26,144,153),'blue':(41,104,181),'navy':(24,56,95),'green':(56,149,71),'pink':(230,115,148),'purple':(125,69,166),'skin1':(176,107,67),'skin2':(224,167,119),'skin3':(108,63,41),'hair':(46,27,19),'denim':(56,86,117),'sand':(222,195,139),'glass':(89,155,177),'wake':(195,231,236),'lamp':(255,230,123),'straw':(223,185,101),'lime':(134,191,70),'silver':(199,195,176)}
G={}
def writejson(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
class Model:
 def __init__(self):self.geo=[]
 def b(self,x,y,z,X,Y,Z,mat,faces=None):
  assert all(a<b for a,b in zip((x,y,z),(X,Y,Z))) and min(x,y,z)>=-6 and max(X,Y,Z)<=6
  self.geo.append({'from':[x,y,z],'to':[X,Y,Z],'material':mat,'faces':faces or {}})
 def save(self,name,root):
  assert name not in G;G[name]=self.geo
  e=[]
  for g in self.geo:
   e.append({'from':[round(8+4*v,4) for v in g['from']],'to':[round(8+4*v,4) for v in g['to']],
    'faces':{f:{'texture':'#'+g['faces'].get(f,g['material']),'uv':[0,0,16,16]} for f in ('north','south','east','west','up','down')}})
  textures={k:'aracaju:item/coast_'+k for k in sorted({v['texture'][1:] for b in e for v in b['faces'].values()})}
  writejson(root/'models/item'/('coast_'+name+'.json'),{'ambientocclusion':False,'textures':textures,'elements':e})
  writejson(root/'items'/('coast_'+name+'.json'),{'model':{'type':'minecraft:model','model':'aracaju:item/coast_'+name}})
def person(m,x,y,z,skin,shirt,pose=0,seated=False,dress=False):
 b=m.b
 if seated:
  # Feet on ground, knees forward, seat at .52 m, upper body above chair.
  b(x-.21,y+.53,z-.13,x+.21,y+.98,z+.13,shirt)
  b(x-.15,y+1.00,z-.14,x+.15,y+1.32,z+.14,skin)
  b(x-.17,y+1.26,z-.16,x+.17,y+1.36,z+.16,'hair')
  for s in (-1,1):
   b(x+s*.115-.085,y+.47,z+.05,x+s*.115+.085,y+.64,z+.39,'denim')
   b(x+s*.115-.08,y+.12,z+.26,x+s*.115+.08,y+.51,z+.41,'denim')
   b(x+s*.115-.09,y+.02,z+.23,x+s*.115+.09,y+.14,z+.50,'black')
   b(x+s*.28-.06,y+.67,z-.085,x+s*.28+.06,y+.95,z+.07,skin)
   if pose and s==1:
    b(x+.20,y+.80,z+.045,x+.34,y+1.03,z+.30,skin);b(x+.205,y+.99,z+.22,x+.32,y+1.17,z+.33,'glass')
   else:b(x+s*.28-.06,y+.66,z+.06,x+s*.28+.06,y+.78,z+.35,skin)
 else:
  b(x-.21,y+.83,z-.12,x+.21,y+1.35,z+.12,shirt)
  b(x-.155,y+1.40,z-.145,x+.155,y+1.71,z+.145,skin)
  b(x-.17,y+1.65,z-.16,x+.17,y+1.79,z+.16,'hair')
  if dress:
   for j in range(4):
    w=.25+.055*j;b(x-w,y+.83-.11*(j+1),z-w*.65,x+w,y+.83-.11*j,z+w*.65,shirt if j%2==0 else 'white')
  for s in (-1,1):
   f=.09*s*(1 if pose==0 else -1)
   b(x+s*.113-.080,y+.12,z+f-.079,x+s*.113+.080,y+.83,z+f+.079,('denim' if not dress else skin))
   b(x+s*.12-.09,y+.015,z+f-.08,x+s*.12+.09,y+.14,z+f+.15,'black')
   a=.17 if pose else .03
   b(x+s*.29-.07,y+.80+a,z-f-.07,x+s*.29+.07,y+1.30,z-f+.07,skin)
def umbrella(m,color):
 b=m.b;b(-.055,0,-.055,.055,2.25,.055,'woodlight')
 # Eight stepped rings with alternating panels across a realistic octagonal canopy.
 for j in range(-5,6):
  z=j*.23;w=1.38*math.sqrt(max(.08,1-(z/1.53)**2));y=2.1-.27*(abs(z)/1.4)**1.5
  for s in (-1,1):
   b(-w if s<0 else 0,y,z-.118,0 if s<0 else w,y+.075,z+.118,color if (j+s)%2==0 else 'white')
 b(-.09,2.16,-.09,.09,2.26,.09,'woodlight')
def chair(m,x,z,c):
 b=m.b
 for a in (-.26,.26):
  for d in (-.60,.53):b(x+a-.045,.02,z+d-.045,x+a+.045,.31,z+d+.045,'wood')
 b(x-.35,.28,z-.72,x+.35,.36,z+.69,'woodlight')
 for j in range(5):b(x-.31,.36+j*.075,z-.70+j*.11,x+.31,.43+j*.075,z-.59+j*.11,c)
 b(x-.31,.36,z-.16,x+.31,.44,z+.67,c)
def beach_group(color):
 m=Model();umbrella(m,color);chair(m,-1.05,.42,'cream');chair(m,1.05,.42,'cream')
 m.b(-.38,0,1.12,.38,.035,2.0,color);m.b(-.28,.03,.77,.24,.34,1.12,'teal');m.b(-.30,.32,.75,.26,.38,1.15,'white')
 return m
def towel(color):
 m=Model();m.b(-.40,.01,-.88,.40,.035,.88,color)
 for z in (-.65,-.35,.35,.65):m.b(-.40,.035,z,.40,.045,z+.08,'white')
 m.b(-.60,.02,.45,-.22,.28,.84,'straw');m.b(-.60,.27,.45,-.22,.31,.84,'woodlight')
 return m
def wheel(b,z,rot):
 # narrow tyre ring in YZ plane, distinct spokes and hubs.
 for i in range(20):
  a=i*math.tau/20;yy=.34+math.sin(a)*.285;zz=z+math.cos(a)*.285
  b(-.047,yy-.052,zz-.052,.047,yy+.052,zz+.052,'rubber')
 for i in range(8):
  a=(i+rot*.5)*math.tau/8
  for k in range(1,5):
   yy=.34+math.sin(a)*k*.056;zz=z+math.cos(a)*k*.056
   b(-.024,yy-.016,zz-.016,.024,yy+.016,zz+.016,'steel')
 b(-.078,.28,z-.06,.078,.40,z+.06,'steel')
def bicycle(color,pose):
 m=Model();b=m.b;wheel(b,-.60,pose);wheel(b,.60,pose)
 # frame approximated using close rectangular segments along tubes.
 def tube(a,c,mat='steel',r=.035):
  for j in range(12):
   t=j/11;p=[a[k]*(1-t)+c[k]*t for k in range(3)]
   b(p[0]-r,p[1]-r,p[2]-r,p[0]+r,p[1]+r,p[2]+r,mat)
 a=(0,.34,-.6);v=(0,.38,-.1);s=(0,.78,-.32);h=(0,.83,.40);f=(0,.34,.6)
 for u,w in [(a,v),(a,s),(s,h),(v,s),(v,h),(h,f)]:tube(u,w,color)
 b(-.13,.79,-.40,.13,.86,-.18,'black');tube(h,(0,1.04,.45));b(-.34,1.02,.41,.34,1.09,.49,'black')
 skin='skin2' if color=='coral' else 'skin3'
 b(-.17,.92,-.27,.17,1.26,.09,color);b(-.15,1.25,-.075,.15,1.49,.195,skin);b(-.17,1.44,-.095,.17,1.58,.22,'white')
 for sgn in (-1,1):
  pz=.12*sgn*(1 if pose==0 else -1)
  tube((sgn*.14,.96,-.24),(sgn*.13,.67,pz), 'denim',.075)
  tube((sgn*.13,.67,pz),(sgn*.12,.40,-pz), 'denim',.052)
  b(sgn*.13-.075,.32,-pz-.11,sgn*.13+.075,.43,-pz+.10,'black')
  tube((sgn*.17,1.17,-.03),(sgn*.25,1.05,.43),skin,.053)
 return m
def boat(kind,color):
 m=Model();b=m.b
 # tapered stepped hull with chine, rubrail and teak deck.
 length=2.55 if kind=='sail' else 2.3
 for j in range(17):
  z=-length+j*2*length/17;Z=z+2*length/17+0.006
  t=(z+Z)/2/length;w=.98*(1-.76*max(0,t)**2-.28*max(0,-t)**3)
  b(-w*.76,-.38,z,w*.76,-.07,Z,'navy')
  b(-w,-.07,z,w,.37,Z,color)
  b(-w,.37,z,w,.43,Z,'white')
  b(-w*.76,.43,z,w*.76,.49,Z,'woodlight')
  for side in (-1,1):
   x=side*w*.94;b(x-.038,.44,z,x+.038,.65,Z,'white')
 b(-.60,.50,-1.20,.60,.72,-.70,'white');b(-.47,.72,-1.12,.47,.77,-.77,'cream')
 b(-.54,.50,.20,.54,.88,.79,'white');b(-.50,.87,.27,.50,1.15,.36,'glass')
 if kind=='sail':
  b(-.055,.48,-.10,.055,4.35,.10,'steel')
  b(-.035,.92,-1.58,.035,.98,.12,'wood')
  for j in range(23):
   y=1.0+j*.14;l=max(.12,1.55*(1-(y-1.0)/3.3))
   b(-.022,y,-l,.030,y+.145,-.04,'white' if j not in (2,3,4) else color)
   l2=max(.09,1.22*(1-(y-1)/3.3));b(-.020,y,.07,.022,y+.145,l2,'cream')
 else:
  b(-.32,.42,-2.36,.32,.88,-2.12,'navy');b(-.25,.78,-2.43,.25,1.10,-2.08,'black')
  for j in range(4):b(-.66-j*.10,-.01,-2.6-j*.25,.66+j*.10,.018,-2.49-j*.25,'wake')
 return m
def stall(color,label):
 m=Model();b=m.b
 for x in (-1.25,1.25):
  for z in (-.8,.8):b(x-.055,0,z-.055,x+.055,2.37,z+.055,'wood')
 b(-1.35,0,-.78,1.35,.80,.78,'wood');b(-1.43,.80,-.86,1.43,.95,.86,'woodlight')
 for j in range(8):
  x=-1.52+j*.38;b(x,2.26,-1.05,x+.38,2.39,1.05,color if j%2 else 'white')
 b(-1.45,1.93,-1.07,1.45,2.27,-.98,'navy',{'north':label,'south':label})
 for x in [-.94,-.5,.1,.55,.98]:
  b(x-.15,.97,-.50,x+.15,1.15,-.20,'straw');b(x-.12,1.15,-.45,x+.12,1.25,-.25,'yellow')
 return m
def bunting():
 m=Model();b=m.b;b(-2.95,0,-.05,-2.85,3.8,.05,'wood');b(2.85,0,-.05,2.95,3.8,.05,'wood')
 for i in range(24):
  x=-2.9+i*.24;y=3.12+.65*(abs(x)/2.9)**2
  b(x,y,-.021,x+.25,y+.035,.021,'straw')
  for j in range(3):
   width=.095*(1-j/3);b(x+.12-width,y-.095*(j+1),-.03,x+.12+width,y-.095*j,.03,('coral','yellow','green','blue','pink','purple')[i%6])
 return m
def stage():
 m=Model();b=m.b
 b(-2.65,.02,-1.65,2.65,.28,1.65,'wood');b(-2.7,.28,-1.70,2.7,.39,1.70,'woodlight')
 for x in (-2.45,2.45):
  for z in (-1.5,1.5):b(x-.08,.4,z-.08,x+.08,3.33,z+.08,'wood')
 b(-2.7,3.3,-1.7,2.7,3.48,1.7,'navy');b(-2.62,2.58,-1.72,2.62,3.28,-1.57,'navy',{'north':'festival_sign','south':'festival_sign'})
 for x in (-2.15,2.15):
  b(x-.28,.4,-1.1,x+.28,1.15,-.50,'black');b(x-.21,.55,-1.12,x+.21,.96,-1.10,'steel')
 for i in range(10):
  x=-2.4+i*.52;b(x-.09,3.11,-1.4,x+.09,3.28,-1.21,'lamp')
 return m
def dance(pose):
 m=Model();person(m,-.37,0,0,'skin3','blue',pose);person(m,.37,0,.03,'skin2','coral',1-pose,dress=True)
 # festive straw hats
 for x in (-.37,.37):m.b(x-.24,1.74,-.23,x+.24,1.83,.23,'straw');m.b(x-.15,1.83,-.14,x+.15,1.96,.14,'straw')
 return m
def lamp():
 m=Model();b=m.b;b(-.065,0,-.065,.065,2.7,.065,'wood');b(-.2,2.68,-.2,.2,3.05,.2,'lamp');b(-.24,3.05,-.24,.24,3.14,.24,'navy');return m
def build(out):
 global G;G={}
 root=Path(out)/'assets/aracaju';tex=root/'textures/item';tex.mkdir(parents=True,exist_ok=True)
 for k,rgb in PAL.items():
  rng=random.Random(k);im=Image.new('RGB',(16,16));im.putdata([tuple(max(0,min(255,c+rng.choice((-2,-1,0,1,2)))) for c in rgb) for _ in range(256)]);im.save(tex/f'coast_{k}.png')
 for k,label,bg,fg in [('milho','MILHO VERDE',(23,93,85),(255,237,148)),('comidas','COMIDAS TÍPICAS',(143,52,43),(250,239,174)),('festival_sign','SÃO JOÃO • ARACAJU',(21,42,73),(255,214,106))]:
  im=Image.new('RGB',(256,64),bg);d=ImageDraw.Draw(im);size=29
  while True:
   f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size);box=d.textbbox((0,0),label,font=f)
   if box[2]-box[0]<246:break
   size-=1
  d.text(((256-(box[2]-box[0]))/2,(64-(box[3]-box[1]))/2-box[1]),label,font=f,fill=fg);im.save(tex/f'coast_{k}.png');PAL[k]=bg
 for k in ('coral','blue','teal'):beach_group(k).save('beach_'+k,root);towel(k).save('towel_'+k,root)
 for j,col in enumerate(('coral','teal','yellow')):
  for pose in (0,1):bicycle(col,pose).save(f'bike_{j}_{pose}',root)
 for j,col in enumerate(('white','teal','coral')):boat('sail' if j==0 else 'motor',col).save('boat_'+str(j),root)
 for j,c in enumerate(('cream','blue','coral','teal')):
  for pose in (0,1):
   m=Model();person(m,0,0,0,('skin1','skin2','skin3','skin2')[j],c,pose,seated=True);m.save(f'guest_{j}_{pose}',root)
 for j in (0,1):dance(j).save(f'dance_{j}',root)
 stall('yellow','milho').save('stall_milho',root);stall('coral','comidas').save('stall_comidas',root)
 bunting().save('bunting',root);stage().save('stage',root);lamp().save('lamp',root)
 return G,PAL
if __name__=='__main__':build(P/'resource_overlay');print(len(G),'models',sum(map(len,G.values())),'cuboids')
