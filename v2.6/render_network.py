from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
P=Path(__file__).parent
plan=json.loads((P/'overlay/City_life_plan.json').read_text());routes=json.loads((P.parent/'v25/routes.json').read_text());walks=json.loads((P/'overlay/City_life_walk_routes.json').read_text())
areas=['caranguejo','arcos','pitu','oceanario','icone','aruana','mercado','centro','mirante','farol','sementeira','por_do_sol','ilha','aeroporto','santo']
names=['Passarela do Caranguejo','Arcos da Orla','Pitú com Pirão da Eliane','Oceanário','Ícone / Grageru','Aruanã Eco Praia Hotel','Mercado Antônio Franco','Centro','Mirante da 13 de Julho','Farol da Coroa do Meio','Parque da Sementeira','Orla Pôr do Sol','Ilha dos Namorados','Aeroporto','Santo Antônio']
size=345;header=88;canvas=Image.new('RGB',(3*size,header+5*(size+36)+20),'#152431');d=ImageDraw.Draw(canvas)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';regular='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
d.text((16,12),'ARACAJU 1:1  /  CITY LIFE',font=ImageFont.truetype(font,24),fill='white')
d.text((16,46),'Ruas e rotas reais do mapa • posição das novas instalações',font=ImageFont.truetype(regular,14),fill='#c0d0d5')
for i,(c,t) in enumerate([('#ffe069','Veículos'),('#63f4bc','Pedestres'),('#ff645a','Semáforo'),('#58cfff','Ponto de ônibus')]):
 x=16+i*250;d.rectangle((x,71,x+12,82),fill=c);d.text((x+18,66),t,font=ImageFont.truetype(regular,13),fill='white')
for i,(key,title) in enumerate(zip(areas,names)):
 a=np.load(P.parent/'v25/maps'/f'{key}.npz');g=a['g'];x0,z0=int(a['x0']),int(a['z0'])
 colors=np.array([[20,25,30],[87,98,105],[147,154,151],[20,70,105],[43,54,49]],np.uint8)
 im=Image.fromarray(colors[g]);ctx=ImageDraw.Draw(im)
 def pt(x,z):return (x-x0,z-z0)
 for r in routes:
  if r['area']!=key:continue
  p=[pt(f['x'],f['z']) for f in r['frames']];ctx.line(p+[p[0]],fill='#ffe069',width=3)
 for w in walks:
  if w['area']!=key and not (key=='mercado' and w['area']=='mercado_interior'):continue
  p=[pt(f['x'],f['z']) for f in w['frames']];ctx.line(p,fill='#63f4bc',width=4)
 for s in plan['signals']:
  if s['area']!=key:continue
  ctx.line([pt(*s['walk_start']),pt(*s['walk_end'])],fill='white',width=3)
  x,z=pt(s['pole']['x'],s['pole']['z']);ctx.ellipse((x-6,z-6,x+6,z+6),fill='#ff645a',outline='white',width=1)
 for s in plan['stops']:
  if s['area']!=key:continue
  x,z=pt(s['x'],s['z']);ctx.rectangle((x-6,z-6,x+6,z+6),fill='#58cfff',outline='white',width=1)
 x,z=pt(float(a['cx']),float(a['cz']));ctx.ellipse((x-5,z-5,x+5,z+5),outline='#fdf2d1',width=2)
 im=im.resize((size-8,size-8),Image.Resampling.LANCZOS);X=(i%3)*size+4;Y=header+(i//3)*(size+36)
 canvas.paste(im,(X,Y));d.text((X,Y+size-3),title,font=ImageFont.truetype(font,15),fill='white')
 stats=f"{sum(s['area']==key for s in plan['signals'])} semáforo   {sum(s['area']==key for s in plan['stops'])} ponto   {sum(w['area']==key or (key=='mercado' and w['area']=='mercado_interior') for w in walks)} percurso"
 d.text((X,Y+size+17),stats,font=ImageFont.truetype(regular,12),fill='#c0d0d5')
canvas.save(P/'Aracaju_v2.6_city_network.png')
