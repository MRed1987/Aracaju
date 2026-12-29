"""Original 1:1 residential detailing, in metres; front faces -Z."""
import sys,importlib.util,math,json,random
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('street_models',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'models.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
COLORS=old.COLORS.copy();COLORS.update({'terracotta':(184,87,52),'clay_light':(211,119,76),'clay_dark':(142,66,45),'stucco':(237,226,207),'sage':(118,157,138),'ochre':(216,166,85),'ivory':(244,239,222),'brick':(163,92,69),'pink':(218,150,137),'iron':(54,63,63),'aqua':(99,165,175),'lavender':(179,165,193),'blossom':(211,66,119)})
old.COLORS.update(COLORS);M=old.M;SCALE=8.
def models():
 g={}
 def add(n,m):g[n]={'parts':m.parts,'scale':SCALE}
 for color in ('ivory','terracotta','sage','aqua','ochre','pink','lavender'):
  # Narrow jambs strictly outside the opening; no glass occlusion.
  m=M()
  for x in (-.58,.48):m.b(x,-.56,-.075,x+.10,.56,.005,color)
  for y in (-.57,.48):m.b(-.58,y,-.10,.58,y+.09,.005,color)
  m.b(-.61,-.61,-.17,.61,-.53,.015,'stucco')
  add('trim_'+color,m)
  # Shutters folded flat against checked adjacent solid facade blocks.
  m=M()
  for x in (-.99,.53):
   m.b(x,-.42,-.10,x+.46,.43,.005,color)
   for y in (-.36,-.24,-.12,0,.12,.24,.36):m.b(x+.035,y,-.14,x+.425,y+.035,-.095,'wood_dark' if color=='terracotta' else 'iron')
  for x in (-.56,.48):m.b(x,-.51,-.08,x+.08,.51,.005,'ivory')
  m.b(-.58,-.54,-.14,.58,-.46,.01,'ivory');m.b(-.57,.46,-.08,.57,.53,.01,'ivory')
  add('shutters_'+color,m)
 # Continuous balcony floor with slender metal balusters; decorative, not a walkable structure.
 for c in ('iron','white','sage'):
  m=M();m.b(-1.03,0,-.96,1.03,.15,.01,'stucco');m.b(-1.06,.12,-.98,1.06,.20,-.91,'concrete')
  for x in (-.98,-.66,-.33,0,.33,.66,.98):
   m.b(x-.023,.16,-.925,x+.023,1.10,-.875,c)
  m.b(-1.02,1.08,-.95,1.02,1.15,-.85,c)
  for x in (-.98,.98):
   for z in (-.60,-.28):m.b(x-.03,.16,z-.03,x+.03,1.1,z+.03,c)
   m.b(x-.045,1.08,-.94,x+.045,1.15,.005,c)
  add('balcony_'+c,m)
 for color in ('stucco','sage','ochre','terracotta','aqua','pink'):
  m=M();m.b(-.48,-.56,-.06,.48,.56,.005,color)
  for x in (-.43,-.29,-.15,-.01,.13,.27,.41):
   m.b(x-.018,-.49,-.13,x+.018,.49,-.059,'ivory')
  m.b(-.51,-.60,-.12,.51,-.50,.01,'stucco');m.b(-.51,.50,-.12,.51,.60,.01,'stucco')
  add('facade_ribs_'+color,m)
 # Tile courses on an external wall-mounted eave; flat cap does not invent a roof.
 m=M()
 for j in range(13):
  x=-1.3+.20*j
  for i in range(3):
   z=-.57+.19*i;y=-.13+.065*i
   m.b(x,y,z,x+.19,y+.095,z+.205,'terracotta' if (i+j)%3 else 'clay_light')
 m.b(-1.31,-.15,-.61,1.31,-.09,-.53,'clay_dark');add('tile_eave',m)
 m=M();m.b(-1.3,-.08,-.25,1.3,.09,.015,'stucco');m.b(-1.32,-.12,-.32,1.32,-.055,-.23,'concrete');add('flat_cornice',m)
 # A ceramic pot with tropical sword leaves, small hibiscus planter and plot boundaries.
 for c in ('terracotta','ivory'):
  m=M()
  for i in range(5):
   r=.22+.025*i;m.b(-r,.06+i*.095,-r,r,.16+i*.095,r,c)
  m.b(-.36,.52,-.36,.36,.60,.36,c);m.b(-.29,.60,-.29,.29,.63,.29,'soil')
  for i in range(7):
   a=i*math.tau/7
   for j in range(4):
    x=math.cos(a)*(.08+j*.08);z=math.sin(a)*(.08+j*.08);y=.63+j*.18
    m.b(x-.07,y,z-.07,x+.07,y+.22,z+.07,'leaf_light' if (i+j)%3==0 else 'leaf')
  add('tropical_pot_'+c,m)
 m=M();m.b(-.64,0,-.29,.64,.27,.29,'stucco');m.b(-.57,.27,-.23,.57,.31,.23,'soil')
 for i,x in enumerate((-.44,-.15,.15,.44)):
  m.b(x-.13,.31,-.17,x+.13,.59,.17,'leaf');m.b(x-.10,.56,-.12,x+.10,.73,.11,'blossom' if i%2 else 'red')
 add('flower_trough',m)
 m=M();m.b(-1.,0,-.12,1.,.34,.12,'stucco')
 for x in (-.95,-.70,-.45,-.20,.05,.30,.55,.80,.95):
  m.b(x-.024,.34,-.046,x+.024,1.28,.046,'iron')
 m.b(-1.,.48,-.05,1.,.53,.05,'iron');m.b(-1.,1.22,-.06,1.,1.28,.06,'iron');add('plot_fence',m)
 m=M();m.b(-1.,0,-.16,1.,1.36,.16,'stucco')
 for y in (.22,.55,.88,1.21):m.b(-1.,y,-.18,1.,y+.035,-.16,'concrete')
 m.b(-1.03,1.36,-.20,1.03,1.44,.20,'terracotta');add('plot_wall',m)
 m=M()
 for x in (-.78,-.40,0,.4,.78):
  m.b(x-.21,0,-.23,x+.21,.76,.23,'leaf_dark');m.b(x-.22,.44,-.29,x+.22,1.03,.29,'leaf');m.b(x-.15,.89,-.21,x+.15,1.14,.21,'leaf_light')
 add('plot_hedge',m)
 m=M()
 for x in (-1.20,1.20):
  m.b(x-.18,0,-.18,x+.18,1.65,.18,'stucco');m.b(x-.22,1.65,-.22,x+.22,1.76,.22,'terracotta')
 add('open_gate_posts',m)
 m=M()
 for i in range(6):
  for j in range(3):
   x=-.90+j*.6;z=-1.32+i*.44
   m.b(x+.016,0,z+.016,x+.583,.023,z+.424,'concrete' if (i+j)%2 else 'stucco')
 add('driveway_pavers',m)
 return g
class Library:
 def __init__(self,root):
  a=Path(root)/'assets/aracaju';self.tex=a/'textures/item';self.models=a/'models/item';self.items=a/'items'
  for p in (self.tex,self.models,self.items):p.mkdir(parents=True,exist_ok=True)
  self.geo=models()
  for k,c in COLORS.items():
   rng=random.Random('aracaju-v34-'+k);im=Image.new('RGB',(16,16));vals=[]
   for y in range(16):
    for x in range(16):
     v=rng.randint(-4,4)+((x%4)-2 if k in ('terracotta','clay_light','wood_dark') else 0);vals.append(tuple(max(0,min(255,i+v)) for i in c))
   im.putdata(vals);im.save(self.tex/f'neighborhood34_{k}.png')
  for n,m in self.geo.items():
   tex={};els=[]
   for p in m['parts']:
    k=p['material'];tex[k]='aracaju:item/neighborhood34_'+k
    els.append({'from':[round(8+16*x/SCALE,5) for x in p['from']],'to':[round(8+16*x/SCALE,5) for x in p['to']],'faces':{q:{'texture':'#'+k,'uv':[0,0,16,16]} for q in ('north','south','east','west','up','down')}})
   (self.models/f'neighborhood34_{n}.json').write_text(json.dumps({'ambientocclusion':False,'textures':tex,'elements':els},separators=(',',':')))
   (self.items/f'neighborhood34_{n}.json').write_text(json.dumps({'model':{'type':'minecraft:model','model':'aracaju:item/neighborhood34_'+n}},separators=(',',':')))
