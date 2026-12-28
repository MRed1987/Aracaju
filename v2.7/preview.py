"""Honest offline previews of checked world surfaces and exact new model cuboids."""
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def f(n,b=False):return ImageFont.truetype(BOLD if b else FONT,n)
COL=np.array([[48,56,63],[228,197,143],[161,171,166],[92,99,105],[44,117,166],[105,153,95]],np.uint8)
NAME={'caranguejo':'Passarela do Caranguejo','arcos':'Arcos da Orla','pitu':'Pitú com Pirão da Eliane','oceanario':'Oceanário','aruana':'Aruanã Eco Praia Hotel','mercado':'Mercados Centrais','centro':'Centro','mirante':'Mirante da 13 de Julho','ilha':'Ilha dos Namorados','por_do_sol':'Orla Pôr do Sol','sementeira':'Parque da Sementeira'}
R_COL={'boat':(75,231,237),'bike':(255,215,59),'beach_walk':(255,147,98),'dance':(239,93,164)}
def render(maps,geo,palette,plan,output):
 output=Path(output);output.mkdir(parents=True,exist_ok=True)
 areas=list(maps);W=1550;panel=490;gap=17;pad=23;rows=math.ceil(len(areas)/3);H=200+rows*(panel+65)+112
 im=Image.new('RGB',(W,H),(18,37,48));d=ImageDraw.Draw(im)
 d.text((pad,24),'ARACAJU  /  COSTA E SÃO JOÃO',font=f(48,True),fill=(255,238,199))
 d.text((pad,91),'v2.7  •  Checked Minecraft terrain surfaces and actual animated circuits',font=f(25),fill=(174,208,211))
 d.text((pad,137),'Every plotted route comes from the same world data used to create the save.',font=f(22),fill=(174,208,211))
 for k,area in enumerate(areas):
  a=maps[area];x=pad+(k%3)*(panel+gap);y=190+(k//3)*(panel+65)
  g=a['g'];rgb=COL[g].copy();h=a['h'];gradient=np.clip((h.astype(np.int32)+1580)*1.3,-12,28).astype(np.int16)
  rgb=np.clip(rgb.astype(np.int16)+gradient[...,None],0,255).astype(np.uint8)
  surface=Image.fromarray(rgb).resize((panel,panel),Image.Resampling.NEAREST);im.paste(surface,(x,y+40))
  d.text((x,y+4),NAME.get(area,area),font=f(21,True),fill=(234,244,238))
  def point(q):
   return (x+(q[0]-a['x0'])*panel/g.shape[1],y+40+(q[1]-a['z0'])*panel/g.shape[0])
  for r in plan['routes']:
   if r['area']!=area:continue
   ps=[point((v['x'],v['z'])) for v in r['frames']];d.line(ps+[ps[0]],fill=(13,41,49),width=6);d.line(ps+[ps[0]],fill=R_COL[r['kind']],width=3)
  for e in plan['scenery']+plan['guests']+plan['merchants']:
   if e['area']!=area:continue
   q=point((e['pos'][0],e['pos'][2]));c=(255,241,199) if e['kind']=='guest' else (231,92,147) if e['kind'].startswith('festival') else (250,158,71)
   d.ellipse((q[0]-4,q[1]-4,q[0]+4,q[1]+4),fill=c,outline=(15,35,43),width=1)
  for ff in plan['festival']:
   if ff['area']!=area:continue
   u=np.array(ff['u']);v=np.array(ff['v']);a0=np.array([ff['x'],ff['z']]);p=[point(a0+i*ff['half_width']*u+j*ff['half_depth']*v) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]]
   d.line(p,fill=(255,105,173),width=4)
  d.rectangle((x,y+40,x+panel,y+40+panel),outline=(171,190,186),width=1)
 # compact real legend, no decorative invented labels
 y=H-91;x=pad
 for title,c in [('Boats',R_COL['boat']),('Bicycles',R_COL['bike']),('Beach walkers',R_COL['beach_walk']),('Festival dancers',R_COL['dance']),('Scene props',(250,158,71)),('Guests',(255,241,199))]:
  d.line((x,y+12,x+24,y+12),fill=c,width=6);d.text((x+32,y),title,font=f(18),fill=(233,243,235));x+=int(d.textlength(title,font=f(18)))+73
 d.text((pad,H-47),'Surface map, not a game screenshot. Simulated sites on checked actual world pavement, sand and water.',font=f(19),fill=(174,208,211))
 im.save(output/'Aracaju_v2.7_coastal_network.png',optimize=True)
 model_sheet(geo,palette,output/'Aracaju_v2.7_models.png')
def model_sheet(G,palette,out):
 samples=[('beach_coral','Beach umbrellas & loungers'),('bike_0_0','Cyclist • animated wheels & rider'),('boat_0','Sailboat'),('boat_1','Motorboat'),('guest_0_1','Seated restaurant guest'),('dance_1','São João dancing couple'),('stall_milho','Festival food stand'),('bunting','Bandeirinhas'),('stage','São João stage')]
 W,H=1600,1520;im=Image.new('RGB',(W,H),(20,41,51));d=ImageDraw.Draw(im)
 d.text((35,25),'COAST & SÃO JOÃO',font=f(52,True),fill=(255,235,191));d.text((37,91),'Original cuboid resource-pack geometry • 1 block = 1 metre • Minecraft Java 1.21.4',font=f(23),fill=(180,213,216))
 def render_model(g,cx,cy,scale):
  # Orthographic viewing along +x,+y,+z. Sort positive-depth visible faces.
  polys=[]
  def project(p):
   x,y,z=p;return (cx+(x-z)*scale*.866,cy+((x+z)*.5-y)*scale)
  for b in g:
   x,y,z=b['from'];X,Y,Z=b['to'];color=palette.get(b['material'],(200,190,155))
   for ps,shade in [([(x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)],1.12), ([(X,y,z),(X,y,Z),(X,Y,Z),(X,Y,z)],.86), ([(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],.98)]:
    dep=sum(a[0]+a[2]+a[1]*.6 for a in ps)/4
    rgb=tuple(min(255,round(a*shade)) for a in color);polys.append((dep,[project(p) for p in ps],rgb))
  for _,p,rgb in sorted(polys,key=lambda v:v[0]):d.polygon(p,fill=rgb)
 for i,(name,label) in enumerate(samples):
  x=35+(i%3)*525;y=152+(i//3)*445
  d.rounded_rectangle((x,y,x+500,y+420),radius=14,fill=(40,66,74),outline=(81,112,118),width=2)
  g=G[name];p=np.array([b[k] for b in g for k in ('from','to')]);w=max(np.ptp(p[:,0])+np.ptp(p[:,2]),2);h=np.ptp(p[:,1])+(np.ptp(p[:,0])+np.ptp(p[:,2]))*.5
  scale=min(112,390/max(1,.866*w),315/max(1,h))
  cy=y+255+min(55,np.ptp(p[:,1])*scale*.22);render_model(g,x+250,cy,scale)
  d.text((x+18,y+371),label,font=f(21,True),fill=(248,235,202))
 d.text((35,1490),'Offline model render; the game client applies its own textures, lighting and interpolation.',font=f(19),fill=(180,213,216))
 im.save(out,optimize=True)
