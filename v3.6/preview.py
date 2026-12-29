"""Offline geometry views of verified saved locations, not game screenshots."""
import math,collections,importlib.util
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from models import COLORS,old,sign_texture
import models as mdl
mdl.text_texture=old.text_texture
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('street_preview',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'preview.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
render,font,block_color,parts=m.render,m.font,m.block_color,m.parts
def previews(path,world,geo,records,samples):
 path.mkdir(parents=True,exist_ok=True)
 fixed={n:g for n,g in geo.items() if not (n.startswith("named_plaque_") or n.startswith("named_wayfinding_"))};rows=math.ceil(len(fixed)/5);im=Image.new('RGB',(1500,125+rows*225),'#13282b');d=ImageDraw.Draw(im)
 d.text((32,22),'ARACAJU 1:1 | CULTURA E SERVIÇOS',font=font(35,True),fill='white');d.text((32,73),'Original public architecture and furniture geometry | Offline render, not a Minecraft screenshot',font=font(20),fill='#b9d1da')
 for i,(n,g) in enumerate(fixed.items()):
  x=25+(i%5)*294;y=115+(i//5)*225;d.rounded_rectangle((x,y,x+280,y+210),radius=10,fill='#254044')
  lo=min(p['from'][1] for p in g['parts']);hi=max(p['to'][1] for p in g['parts']);w=max(max(abs(p['from'][0]),abs(p['to'][0])) for p in g['parts']);sc=min(88,135/max(.9,hi-lo),100/max(.5,w))
  render(d,[(p['from'],p['to'],COLORS[p['material']]) for p in g['parts']],(x+140,y+99+(hi+lo)/2*sc),sc)
  d.text((x+12,y+180),n.replace('_',' ').title(),font=font(17,True),fill='white')
 im.save(path/'Aracaju_v3.6_model_atlas.png')
 points=[(r['pos'][0],r['pos'][2]) for r in records];x0=min(x for x,z in points);x1=max(x for x,z in points);z0=min(z for x,z in points);z1=max(z for x,z in points);S=min(1100/max(1,x1-x0),1420/max(1,z1-z0))
 im=Image.new('RGB',(1250,1620),'#13282b');d=ImageDraw.Draw(im);d.text((34,20),'ARACAJU | VERIFIED PUBLIC DETAIL LOCATIONS',font=font(28,True),fill='white');d.text((34,62),'Actual saved-world coordinates, source-matched public sites; not a boundary map.',font=font(18),fill='#b9d1da')
 colors={'Facade':'#7bc9fb','Interior':'#e9a280','Wayfinding':'#5adb96','Named site':'#ffce64'}
 def category(r):
  return 'Named site' if r.get('reference_key') or r['model']=='named_plaque' else 'Interior' if r['detail_type']=='interior' else 'Wayfinding' if r['detail_type']=='wayfinding' else 'Facade'
 for r in records:
  x,y,z=r['pos'];a=60+(x-x0)*S;b=110+(z-z0)*S;d.ellipse((a-2,b-2,a+2,b+2),fill=colors[category(r)])
 for i,(name,col) in enumerate(colors.items()):
  x=42+i*298;y=1540;d.ellipse((x,y+3,x+14,y+17),fill=col);d.text((x+22,y),name,font=font(17),fill='white')
 im.save(path/'Aracaju_v3.6_location_map.png')
 chosen=[]
 seen=set()
 for r in [v for v in records if v.get('reference_key')]+samples:
  key=(r.get('reference_key') or r['category'],r['detail_type'] if r['detail_type']!='interior' else 'interior')
  if key in seen:continue
  chosen.append(r);seen.add(key)
  if len(chosen)>=8:break
 im=Image.new('RGB',(1500,125+math.ceil(len(chosen)/2)*460),'#13282b');d=ImageDraw.Draw(im);d.text((30,20),'ARACAJU 1:1 | SAVED PUBLIC DETAILS',font=font(32,True),fill='white');d.text((30,65),'Original saved blocks + new model geometry at verified coordinates | Offline render',font=font(20),fill='#b9d1da')
 for i,r in enumerate(chosen):
  x=24+(i%2)*740;y=110+(i//2)*460;d.rounded_rectangle((x,y,x+720,y+440),radius=10,fill='#254044')
  sx,sy,sz=map(math.floor,r['pos']);origin=(sx,sy,sz);items=[]
  # Rotate scene by cardinal view toward actual facade. Cut away building interior.
  theta=math.radians(-round(r['yaw']/90)*90);cs,ss=math.cos(theta),math.sin(theta)
  def tr(a,b):
   pts=[(cs*u+ss*w,v,-ss*u+cs*w) for u in (a[0],b[0]) for v in (a[1],b[1]) for w in (a[2],b[2])]
   return tuple(min(t[j] for t in pts) for j in range(3)),tuple(max(t[j] for t in pts) for j in range(3))
  for a in range(-4,5):
   for c in range(-4,5):
    for h in range(-3,4):
     aa,bb=tr((a,h,c),(a+1,h+1,c+1))
     # Retain near-wall actual geometry without allowing foreground to hide focal detail.
     if aa[2]>2.0 or (aa[2]<-1.6 and h>-.5) or (r['detail_type']=='interior' and h>2):continue
     try:b=world.get(sx+a,sy+h,sz+c)
     except ValueError:continue
     if b not in ('air','cave_air','void_air','light'):items.append((aa,bb,block_color(b)))
  for v in records:
   a,b,c=v['pos']
   if abs(a-sx)<4.5 and abs(c-sz)<4.5 and abs(b-sy)<3.5:
    for aa,bb,col in parts(v,geo,origin):a0,b0=tr(aa,bb);items.append((a0,b0,col))
  render(d,items,(x+355,y+224),44)
  d.text((x+18,y+371),(r.get('public_name') or r['category'].title())[:45]+' | '+r['model'].replace('_',' ')[:18],font=font(20,True),fill='white')
  d.text((x+18,y+405),f'Actual saved position: {sx}, {sy}, {sz}',font=font(17),fill='#b9d1da')
  if r.get('sign_label'):
   tex=sign_texture(r['sign_label'],r['sign_subtitle']);tex.thumbnail((245,62));im.paste(tex,(x+18,y+16))
 im.save(path/'Aracaju_v3.6_saved_public_details.png')
