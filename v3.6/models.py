"""Original 1 m-scale civic architecture and furnishings. No copied images or logos."""
import math,json,random,hashlib,importlib.util
from pathlib import Path
from PIL import Image,ImageDraw
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('street_models',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'models.py')
old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
COLORS=old.COLORS.copy();COLORS.update({'ivory':(244,235,213),'limestone':(202,189,159),'ochre':(216,171,103),'rose':(194,130,114),'terracotta':(169,89,61),'bronze':(126,91,51),'gold':(208,170,74),'marble':(230,225,222),'slate':(75,84,93),'indigo':(39,70,111),'burgundy':(143,43,61),'chalk':(47,76,61),'linen':(230,221,204),'sign_placeholder':(32,66,79)})
old.COLORS.update(COLORS);M=old.M;SCALE=8.
def models():
 g={}
 def add(n,m):g[n]={'parts':m.parts,'scale':SCALE}
 # Facade relief only: the backing wall remains unmodified. Front is local -Z.
 for c in ('ivory','limestone','marble','ochre','rose'):
  m=M()
  m.b(-.27,0,-.18,.27,.15,.015,c);m.b(-.21,.15,-.14,.21,.27,.015,c)
  m.b(-.16,.27,-.11,.16,2.52,.012,c)
  for x in (-.11,0,.11):m.b(x-.022,.30,-.135,x+.022,2.51,-.105,'ivory')
  m.b(-.22,2.52,-.16,.22,2.68,.012,c);m.b(-.28,2.68,-.21,.28,2.82,.012,c)
  add('pilaster_'+c,m)
  m=M()
  for j,(y,w,dep) in enumerate(((0,.94,.13),(.10,1.02,.18),(.21,1.11,.24))):
   m.b(-w,y,-dep,w,y+.105,.015,c)
  for x in (-.86,-.57,-.28,0,.28,.57,.86):m.b(x-.07,-.10,-.18,x+.07,0,.012,'ivory')
  add('cornice_'+c,m)
  # Pointed Gothic frame: thin decorative bands leave existing glazing visible.
  m=M()
  for x in (-.57,.47):m.b(x,-.95,-.10,x+.10,.35,.012,c)
  for j in range(7):
   k=j/7;x=.52*(1-k);y=.35+j*.115
   for a in (-x,x):m.b(a-.075,y,-.12,a+.075,y+.16,.012,c)
  m.b(-.64,-1.02,-.16,.64,-.91,.012,c);add('ogival_'+c,m)
  # Rounded classical surround.
  m=M()
  for x in (-.56,.46):m.b(x,-.95,-.09,x+.10,.39,.012,c)
  for j in range(13):
   a=math.pi*j/12;x=.51*math.cos(a);y=.38+.51*math.sin(a)
   m.b(x-.09,y-.075,-.12,x+.09,y+.09,.012,c)
  m.b(-.64,-1.02,-.17,.64,-.91,.012,c);add('round_arch_'+c,m)
 # Classical pediment as relief, not a fictional roof replacement.
 m=M();m.b(-1.43,0,-.19,1.43,.14,.012,'limestone')
 for j in range(10):
  x=-1.38+j*.138;y=.14+j*.076
  m.b(x,y,-.18,x+.20,y+.13,.015,'ivory');m.b(-x-.20,y,-.18,-x,y+.13,.015,'ivory')
 m.b(-.15,.88,-.21,.15,1.01,.012,'ivory');add('classical_pediment',m)
 m=M();m.b(-1.45,.03,-.20,1.45,.18,.012,'slate')
 m.b(-1.43,.18,-.13,1.43,.30,.015,'marble')
 for x in (-1.20,-.60,0,.60,1.20):m.b(x-.035,.045,-.225,x+.035,.15,-.195,'metal')
 add('modern_fascia',m)
 # A public institutional sign: dynamic original two-line lettering applied at build.
 m=M();m.b(-1.40,-.35,-.10,1.40,.35,.015,'limestone')
 m.b(-1.34,-.29,-.125,1.34,.29,-.10,'sign_placeholder',{'north'});add('named_plaque',m)
 # General cultural wayfinding on a low stand, safely off paths.
 m=M();m.b(-.45,0,-.25,.45,.12,.25,'limestone')
 for x in (-.28,.28):m.b(x-.05,.12,-.06,x+.05,1.20,.06,'bronze')
 m.b(-.78,1.04,-.09,.78,1.60,.07,'bronze')
 m.b(-.73,1.09,-.105,.73,1.55,-.09,'sign_placeholder',{'north'});add('named_wayfinding',m)
 # Interior furnishings, 1:1, no collision, fitted only onto existing interior floor.
 m=M()
 for x in (-.82,.82):
  m.b(x-.075,0,-.30,x+.075,.48,.30,'wood_dark')
  m.b(x-.075,.45,.23,x+.075,1.00,.31,'wood_dark')
 m.b(-.95,.42,-.28,.95,.50,.30,'wood');m.b(-.95,.61,.22,.95,.98,.30,'wood')
 m.b(-.96,.97,.20,.96,1.02,.32,'wood_dark');m.b(-.96,.36,-.70,.96,.40,-.55,'wood')
 for x in (-.80,.80):m.b(x-.05,0,-.65,x+.05,.36,-.57,'wood_dark')
 add('church_pew',m)
 m=M();m.b(-.79,0,-.40,.79,.13,.40,'marble')
 for x in (-.63,.63):m.b(x-.12,.13,-.29,x+.12,.82,.29,'marble')
 m.b(-.85,.79,-.43,.85,.93,.43,'marble');m.b(-.73,.93,-.35,.73,.975,.35,'linen')
 for x in (-.56,.56):
  m.b(x-.055,.98,-.04,x+.055,1.03,.04,'bronze');m.b(x-.028,1.03,-.028,x+.028,1.32,.028,'ivory')
 m.b(-.045,.98,-.03,.045,1.63,.03,'bronze');m.b(-.24,1.39,-.03,.24,1.47,.03,'bronze');add('altar',m)
 m=M()
 for x in (-.64,.64):
  for z in (-.24,.24):m.b(x-.035,0,z-.035,x+.035,.73,z+.035,'metal')
 m.b(-.78,.71,-.32,.78,.79,.32,'wood')
 for x in (-.40,.40):
  m.b(x-.10,.79,-.16,x+.10,.823,.10,'blue');m.b(x-.09,.823,-.15,x+.09,.84,.09,'linen')
  for dx in (-.19,.19):
   for z in (.52,.84):m.b(x+dx-.025,0,z-.025,x+dx+.025,.44,z+.025,'metal')
  m.b(x-.22,.42,.49,x+.22,.47,.86,'wood');m.b(x-.22,.70,.82,x+.22,.99,.87,'wood')
 add('school_desk_pair',m)
 m=M()
 for x in (-.86,.86):m.b(x-.05,0,-.12,x+.05,1.97,.10,'wood_dark')
 m.b(-1.02,.83,-.08,1.02,1.97,.08,'wood');m.b(-.94,.90,-.10,.94,1.89,-.08,'chalk')
 m.b(-.95,.83,-.18,.95,.89,-.08,'wood_dark')
 for j in range(5):m.b(-.77,1.59-j*.13,-.12,-.31+(j%3)*.10,1.61-j*.13,-.10,'ivory')
 add('classroom_board',m)
 m=M();m.b(-.60,0,-.38,.60,.79,.38,'wood_dark');m.b(-.64,.79,-.42,.64,.85,.42,'marble')
 # Glass represented by delicate pale frames, leaving clear view of original exhibit.
 for x in (-.58,.58):
  for z in (-.36,.36):m.b(x-.025,.85,z-.025,x+.025,1.48,z+.025,'bronze')
 for z in (-.36,.36):m.b(-.60,1.45,z-.022,.60,1.50,z+.022,'bronze')
 for x in (-.58,.58):m.b(x-.022,1.45,-.36,x+.022,1.50,.36,'bronze')
 m.b(-.25,.85,-.16,.23,.90,.17,'linen')
 for j in range(5):
  w=.13+.028*min(j,4-j);m.b(-w,.90+j*.075,-w,w,.976+j*.075,w,'terracotta')
 add('museum_case',m)
 m=M();m.b(-.33,0,-.33,.33,.10,.33,'limestone');m.b(-.27,.10,-.27,.27,1.02,.27,'limestone');m.b(-.38,1.02,-.38,.38,1.10,.38,'marble')
 for j in range(7):
  w=.20+.02*min(j,6-j);m.b(-w,1.10+j*.084,-w,w,1.185+j*.084,w,'terracotta')
 m.b(-.16,1.69,-.16,.16,1.75,.16,'bronze');add('ceramic_exhibit',m)
 m=M();m.b(-.88,0,-.40,.88,.94,.40,'wood_dark');m.b(-.93,.94,-.44,.93,1.02,.44,'marble')
 m.b(-.82,.20,-.425,.82,.83,-.40,'indigo')
 m.b(.28,1.02,-.12,.62,1.10,.14,'black');m.b(.33,1.10,-.08,.57,1.42,.02,'black');m.b(.35,1.14,-.095,.55,1.39,-.08,'glass')
 add('reception_desk',m)
 m=M()
 for x in (-.79,.79):
  for z in (-.29,.29):m.b(x-.04,0,z-.04,x+.04,1.69,z+.04,'metal')
 m.b(-.87,1.62,-.34,.87,1.71,.34,'wood_dark')
 for j,x in enumerate((-.65,-.39,-.13,.13,.39,.65)):
  c=('ochre','indigo','rose','linen','burgundy','teal')[j]
  m.b(x-.02,1.43,-.035,x+.02,1.63,.035,'metal')
  m.b(x-.105,.84,-.19,x+.105,1.44,.19,c);m.b(x-.12,1.16,-.28,x+.12,1.43,.28,c)
 add('retail_clothes_rack',m)
 m=M()
 for x in (-.85,.85):m.b(x-.045,0,-.32,x+.045,1.68,.32,'metal')
 for h in (.18,.63,1.08,1.56):
  m.b(-.90,h,-.35,.90,h+.07,.35,'wood')
  for j,x in enumerate((-.69,-.41,-.13,.15,.43,.70)):
   c=('red','ochre','teal','linen')[(j+int(h*10))%4]
   m.b(x-.105,h+.07,-.26,x+.105,h+.33,.25,c)
 add('retail_shelf',m)
 m=M()
 for x in (-.70,0,.70):
  m.b(x-.26,0,-.24,x+.26,.12,.26,'metal');m.b(x-.035,.12,-.035,x+.035,.46,.035,'metal')
  m.b(x-.30,.44,-.28,x+.30,.56,.27,'burgundy');m.b(x-.30,.53,.18,x+.30,1.17,.31,'burgundy')
  m.b(x-.33,.70,-.19,x-.27,.77,.27,'metal');m.b(x+.27,.70,-.19,x+.33,.77,.27,'metal')
 add('theatre_seats',m)
 m=M()
 for x in (-.53,.53):
  for z in (-.25,.25):m.b(x-.04,0,z-.04,x+.04,.76,z+.04,'metal')
 m.b(-.64,.72,-.34,.64,.85,.34,'marble');m.b(-.62,.85,-.32,.62,.97,.32,'linen');m.b(-.52,.97,.12,-.10,1.06,.31,'white')
 add('clinic_couch',m)
 m=M()
 for x in (-.80,.80):m.b(x-.08,0,-.30,x+.08,1.78,.30,'wood_dark')
 for h in (.12,.54,.97,1.40,1.75):
  m.b(-.87,h,-.31,.87,h+.06,.31,'wood')
  if h<1.6:
   for j in range(14):
    x=-.77+j*.111;c=('indigo','rose','ochre','burgundy','teal','linen')[j%6]
    m.b(x,h+.06,-.21,x+.09,h+.34+(j%3)*.04,.22,c)
 add('library_bookcase',m)
 m=M()
 for x in (-.55,.55):
  m.b(x-.06,0,-.30,x+.06,.75,.30,'metal')
 m.b(-.71,.72,-.36,.71,.80,.36,'wood');m.b(-.66,.08,.23,.66,.48,.31,'wood_dark')
 m.b(-.25,.80,-.13,.25,.85,.14,'black');m.b(-.21,.85,-.03,.21,1.18,.04,'black');m.b(-.19,.89,-.045,.19,1.16,-.03,'glass')
 add('public_office_desk',m)
 return g
def sign_texture(label,subtitle):
 im=Image.new('RGB',(768,192),'#203d49');d=ImageDraw.Draw(im);d.rectangle((5,5,762,186),outline='#d7bd85',width=4);d.line((30,131,738,131),fill='#d7bd85',width=2)
 words=label.split();lines=[label]
 if len(label)>27 and len(words)>2:
  j=min(range(1,len(words)),key=lambda i:abs(len(' '.join(words[:i]))-len(' '.join(words[i:]))));lines=[' '.join(words[:j]),' '.join(words[j:])]
 for size in range(61 if len(lines)==1 else 48,12,-1):
  f=old.font(size);bs=[d.textbbox((0,0),x,font=f) for x in lines]
  if max(b[2]-b[0] for b in bs)<710:break
 for i,(l,b) in enumerate(zip(lines,bs)):d.text(((768-(b[2]-b[0]))/2,65 if len(lines)==1 else 16+i*54),l,font=f,anchor='lt',fill='#f3ead4')
 f=old.font(23);b=d.textbbox((0,0),subtitle,font=f);d.text(((768-b[2])/2,147),subtitle,font=f,fill='#d7bd85')
 return im
class Library:
 def __init__(self,root):
  a=Path(root)/'assets/aracaju';self.tex=a/'textures/item';self.models=a/'models/item';self.items=a/'items'
  for p in (self.tex,self.models,self.items):p.mkdir(parents=True,exist_ok=True)
  self.geo=models()
  for k,c in COLORS.items():
   rng=random.Random('aracaju-v36-'+k);im=Image.new('RGB',(16,16));im.putdata([tuple(max(0,min(255,i+rng.randint(-3,3))) for i in c) for _ in range(256)]);im.save(self.tex/f'public36_{k}.png')
  for n,m in self.geo.items():self.store(n,m)
 def store(self,n,m):
  tex={};els=[]
  for p in m['parts']:
   k=p['material'];tex[k]='aracaju:item/public36_'+k
   els.append({'from':[round(8+16*x/SCALE,5) for x in p['from']],'to':[round(8+16*x/SCALE,5) for x in p['to']],'faces':{q:{'texture':'#'+k,'uv':[0,0,16,16]} for q in p.get('faces',('north','south','east','west','up','down'))}})
  (self.models/f'public36_{n}.json').write_text(json.dumps({'ambientocclusion':False,'textures':tex,'elements':els},separators=(',',':')))
  (self.items/f'public36_{n}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/public36_'+n}},separators=(',',':')))
 def sign(self,model,label,subtitle):
  n=model+'_'+hashlib.sha256((label+'|'+subtitle).encode()).hexdigest()[:16]
  if n in self.geo:return n
  tk='sign_'+n;sign_texture(label,subtitle).save(self.tex/f'public36_{tk}.png')
  g={'parts':[{**p,'material':tk if p['material']=='sign_placeholder' else p['material']} for p in self.geo[model]['parts']],'scale':SCALE}
  self.geo[n]=g;self.store(n,g);return n
