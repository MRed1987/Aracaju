"""Actual saved-block landscape previews; offline geometry, not client screenshots."""
import math,collections,importlib.util
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from models import COLORS,old
import models as mdl
mdl.text_texture=old.text_texture
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('street35_preview',P.parent/('v3.3' if (P.parent/'v3.3').exists() else 'v33')/'preview.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m);render,font,block_color,parts=m.render,m.font,m.block_color,m.parts
def previews(path,world,geo,records,samples,plants):
 path.mkdir(parents=True,exist_ok=True)
 rows=math.ceil(len(geo)/5);im=Image.new('RGB',(1500,125+rows*225),'#13282b');d=ImageDraw.Draw(im)
 d.text((32,22),'ARACAJU 1:1 | NATUREZA E LAZER',font=font(35,True),fill='white');d.text((32,73),'Original landscape model geometry | Offline render, not a Minecraft screenshot',font=font(20),fill='#b9d1da')
 for i,(n,g) in enumerate(geo.items()):
  x=25+(i%5)*294;y=115+(i//5)*225;d.rounded_rectangle((x,y,x+280,y+210),radius=10,fill='#254044')
  lo=min(p['from'][1] for p in g['parts']);hi=max(p['to'][1] for p in g['parts']);w=max(max(abs(p['from'][0]),abs(p['to'][0])) for p in g['parts']);sc=min(100,135/max(.9,hi-lo),100/max(.5,w))
  if n.startswith('lines_'):
   for p in g['parts']:
    a,b=p['from'],p['to'];d.rectangle((x+140+a[0]*130,y+93+a[2]*130,x+140+b[0]*130,y+93+b[2]*130),fill=COLORS[p['material']])
  else:render(d,[(p['from'],p['to'],COLORS[p['material']]) for p in g['parts']],(x+140,y+99+(hi+lo)/2*sc),sc)
  d.text((x+12,y+180),n.replace('_',' ').title(),font=font(17,True),fill='white')
 im.save(path/'Aracaju_v3.5_model_atlas.png')
 points=[(r['pos'][0],r['pos'][2]) for r in records]+[(r['x'],r['z']) for r in plants];x0=min(x for x,z in points);x1=max(x for x,z in points);z0=min(z for x,z in points);z1=max(z for x,z in points);S=min(1100/max(1,x1-x0),1420/max(1,z1-z0))
 im=Image.new('RGB',(1250,1620),'#13282b');d=ImageDraw.Draw(im);d.text((34,20),'ARACAJU | VERIFIED LANDSCAPE LOCATIONS',font=font(28,True),fill='white');d.text((34,62),'Actual saved-world coordinates of placed models and vanilla plants.',font=font(18),fill='#b9d1da')
 colors={'Plant blocks':'#a0d26c','Vegetation':'#32bd91','Wetland / shore':'#67c7ed','Recreation':'#f6c26c'}
 def point(x,z,col,r):
  a=60+(x-x0)*S;b=110+(z-z0)*S;d.ellipse((a-r,b-r,a+r,b+r),fill=col)
 for r in plants:point(r['x'],r['z'],colors['Plant blocks'],1)
 for r in records:
  x,y,z=r['pos'];k=r['kind'];cat='Recreation' if k.startswith(('court','sport','mapped')) else 'Wetland / shore' if k.startswith(('mangrove','wetland','lagoon')) else 'Vegetation';point(x,z,colors[cat],2.2)
 for i,(name,col) in enumerate(colors.items()):
  x=42+i*298;y=1540;d.ellipse((x,y+3,x+14,y+17),fill=col);d.text((x+22,y),name,font=font(17),fill='white')
 im.save(path/'Aracaju_v3.5_location_map.png')
 wanted=['park_vegetation','mangrove_shallows','mangrove_bank','lagoon_bank','woodland_vegetation','wetland_sedge','coastal_vegetation','mapped_playground','mapped_picnic','sport_equipment_goal_full','sport_equipment_basket_hoop']
 chosen=[r for k in wanted for r in samples if r['kind']==k][:8]
 if not chosen:chosen=samples[:6]
 im=Image.new('RGB',(1500,125+math.ceil(len(chosen)/2)*460),'#13282b');d=ImageDraw.Draw(im);d.text((30,20),'ARACAJU 1:1 | SAVED LANDSCAPE DETAILS',font=font(32,True),fill='white');d.text((30,65),'Original saved blocks + new model geometry and real vegetation | Offline render',font=font(20),fill='#b9d1da')
 for i,r in enumerate(chosen):
  x=24+(i%2)*740;y=110+(i//2)*460;d.rounded_rectangle((x,y,x+720,y+440),radius=10,fill='#254044')
  sx,sy,sz=map(math.floor,r['pos']);origin=(sx,sy,sz);items=[]
  for a in range(-5,6):
   for c in range(-5,6):
    for h in range(-2,3):
     if h>=1 and (a>0 or c<-2):continue
     try:b=world.get(sx+a,sy+h,sz+c)
     except ValueError:continue
     if b not in ('air','cave_air','void_air','light'):items.append(((a,h,c),(a+1,h+1,c+1),block_color(b)))
  for v in records:
   a,b,c=v['pos']
   if not v['kind'].startswith('court_') and abs(a-sx)<6 and abs(c-sz)<6 and abs(b-sy)<4:items.extend(parts(v,geo,origin))
  for v in plants:
   a,b,c=v['x']-sx,v['y']-sy,v['z']-sz
   if -5<=a<=5 and -5<=c<=5 and -2<=b<=3:
    col=(110,154,70) if v['new'] not in ('azure_bluet','oxeye_daisy','dandelion') else (220,220,146);items.append(((a+.25,b,c+.25),(a+.75,b+.45,c+.75),col))
  render(d,items,(x+355,y+260),35 if r['radius']<3 else 27)
  d.text((x+18,y+371),(r['kind'].replace('_',' ').title()+' | '+r['site_name'])[:56],font=font(20,True),fill='white')
  d.text((x+18,y+405),f'Actual saved position: {sx}, {sy}, {sz}',font=font(17),fill='#b9d1da')
 im.save(path/'Aracaju_v3.5_saved_landscape_details.png')
 # Actual field surface color + transformed line and equipment geometry.
 courts=[r for r in samples if r['kind'].startswith('court_')][:6]
 if courts:
  im=Image.new('RGB',(1500,125+math.ceil(len(courts)/2)*475),'#13282b');d=ImageDraw.Draw(im);d.text((30,20),'ARACAJU 1:1 | VERIFIED SPORTS COURTS',font=font(32,True),fill='white');d.text((30,65),'Actual saved flat ground and new mapped-footprint line layouts | Offline plan view',font=font(20),fill='#b9d1da')
  for i,r in enumerate(courts):
   x=24+i%2*740;y=110+i//2*475;d.rounded_rectangle((x,y,x+720,y+455),radius=10,fill='#254044');sx,sy,sz=r['pos'];R=math.hypot(r['playing_width_m'],r['playing_length_m'])/2+3;sc=min(330/(2*R),12);cx=x+360;cy=y+192
   h=math.floor(sy)-1
   for X in range(math.floor(sx-R),math.ceil(sx+R)):
    for Z in range(math.floor(sz-R),math.ceil(sz+R)):
     if math.hypot(X+.5-sx,Z+.5-sz)>R:continue
     try:b=world.get(X,h,Z)
     except ValueError:continue
     d.rectangle((cx+(X-sx)*sc,cy+(Z-sz)*sc,cx+(X+1-sx)*sc,cy+(Z+1-sz)*sc),fill=block_color(b))
   for v in records:
    if v['source_id']!=r['source_id'] or v['source_type']!=r['source_type'] or not v['kind'].startswith(('court_','sport_equipment_')):continue
    for a,b,col in parts(v,geo,(sx,sy,sz)):
     d.rectangle((cx+a[0]*sc,cy+a[2]*sc,cx+b[0]*sc+1,cy+b[2]*sc+1),fill=col)
   d.text((x+18,y+380),r['kind'].replace('_',' ').title()+' | '+r['site_name'][:32],font=font(20,True),fill='white')
   d.text((x+18,y+415),f"{r['playing_width_m']:.1f} x {r['playing_length_m']:.1f} m • actual saved location {int(sx)}, {int(sz)}",font=font(16),fill='#b9d1da')
  im.save(path/'Aracaju_v3.5_saved_sports_courts.png')
