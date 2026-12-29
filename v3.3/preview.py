"""Offline verified geometry views. No game screenshots."""
import math,collections
from PIL import Image,ImageDraw,ImageFont
from models import COLORS,text_texture
def font(n,b=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def shade(c,v):return tuple(max(0,min(255,round(i*v))) for i in c)
def render(draw,parts,center,scale):
 faces=[]
 def proj(x,y,z):return center[0]+(x+z)*scale*.866,center[1]+(x-z)*scale*.43-y*scale
 for p,q,c in parts:
  x,y,z=p;X,Y,Z=q
  for f,m in [([(x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)],1.), ([(X,y,z),(X,Y,z),(X,Y,Z),(X,y,Z)],.76), ([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)],.87)]:
   depth=sum(a-c for a,b,c in f)/4+sum(b for a,b,c in f)/4*.35;faces.append((depth,f,shade(c,m)))
 for _,f,c in sorted(faces,key=lambda v:v[0]):draw.polygon([proj(*v) for v in f],fill=c)
def rgb(k):
 if k.startswith('sign_'):return COLORS['blue']
 return COLORS.get(k,(150,150,145))
def block_color(b):
 if b in ('gray_concrete','gray_terracotta','cyan_terracotta','gray_concrete_powder'):return (79,83,86)
 if b in ('water',):return (66,133,164)
 if b in ('grass_block','moss_block'):return (103,143,77)
 if 'leaves' in b:return (70,111,55)
 if 'sand' in b:return (211,191,148)
 for name,c in [('light_gray',(181,181,173)),('white',(230,228,215)),('yellow',(219,178,65)),('red',(171,88,68)),('blue',(92,130,160)),('green',(112,160,103)),('brown',(141,100,66)),('black',(54,55,53))]:
  if b.startswith(name+'_'):return c
 if 'planks' in b or 'log' in b:return (158,118,81)
 if 'glass' in b:return (152,195,206)
 if 'brick' in b:return (160,96,81)
 return (165,164,154)
def parts(r,geo,origin):
 # Model geometry is rotated to its actual saved yaw. Wire lines omitted from cropped views.
 theta=math.radians(r.get('yaw',0));c,s=math.cos(theta),math.sin(theta);sx,sy,sz=[a-b for a,b in zip(r['pos'],origin)];scale=[k/8 for k in r.get('scale',[8,8,8])]
 for v in geo[r['model']]['parts']:
  a,b=v['from'],v['to'];pts=[(c*x*scale[0]+s*z*scale[2]+sx,y*scale[1]+sy,-s*x*scale[0]+c*z*scale[2]+sz) for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]
  yield tuple(min(t[i] for t in pts) for i in range(3)),tuple(max(t[i] for t in pts) for i in range(3)),rgb(v['material'])
def previews(path,world,geo,records,samples):
 path.mkdir(parents=True,exist_ok=True)
 # Atlas of fixed models and representative named signage.
 fixed=[(n,g) for n,g in geo.items() if not n.startswith(('street_','business_','stop_')) or n=='stop_post']
 dyn=[(n,g) for n,g in geo.items() if g.get('text')][:5]
 allmodels=fixed+dyn;rows=math.ceil(len(allmodels)/5);im=Image.new('RGB',(1500,125+rows*265),'#14242a');d=ImageDraw.Draw(im)
 d.text((32,22),'ARACAJU 1:1 | REAL STREETSCAPE MODELS',font=font(34,True),fill='white');d.text((32,70),'Original vanilla resource geometry • Offline render, not a Minecraft screenshot',font=font(21),fill='#b9d1da')
 for i,(n,g) in enumerate(allmodels):
  x=25+(i%5)*294;y=115+(i//5)*265;d.rounded_rectangle((x,y,x+280,y+250),radius=10,fill='#263940');height=max(p['to'][1] for p in g['parts']);width=max(max(abs(p['from'][0]),abs(p['to'][0])) for p in g['parts'])
  scale=min(67,175/max(1.0,height),75/max(.5,width));render(d,[(p['from'],p['to'],rgb(p['material'])) for p in g['parts']],(x+140,y+185),scale)
  label=g.get('text',n.replace('_',' ').title())
  if len(label)>27:label=label[:25]+'…'
  if g.get('text'):
   tex=text_texture(g['text'],g['style']);tex.thumbnail((190,48));im.paste(tex,(x+8,y+12))
  d.text((x+12,y+215),label,font=font(16,True),fill='white')
 im.save(path/'Aracaju_v3.3_model_atlas.png')
 # Actual geographic distribution (not photos).
 points=[(r['pos'][0],r['pos'][2]) for r in records];x0=min(x for x,z in points);x1=max(x for x,z in points);z0=min(z for x,z in points);z1=max(z for x,z in points);S=min(1100/max(1,x1-x0),1420/max(1,z1-z0))
 im=Image.new('RGB',(1250,1620),'#14242a');d=ImageDraw.Draw(im);d.text((34,20),'ARACAJU | VERIFIED STREETSCAPE LOCATIONS',font=font(28,True),fill='white');d.text((34,62),'Actual saved-world display positions; original geometry is in the ZIP.',font=font(18),fill='#b9d1da')
 palette={'sign':'#6dcaff','lighting':'#ffce64','greenery':'#5adb96','road':'#faf1d4','utilities':'#ce9df5','furniture':'#f89275'}
 def category(k):
  if k in ('street_name','business_sign','stop_sign'):return 'sign'
  if k in ('mapped_lamp','inferred_lamp','traffic_signal'):return 'lighting'
  if k in ('mapped_tree','inferred_waterfront_palm'):return 'greenery'
  if k in ('crosswalk_stripe','curb_segments','parking_line'):return 'road'
  if k.startswith('utility'):return 'utilities'
  return 'furniture'
 for r in records:
  x,y,z=r['pos'];a=60+(x-x0)*S;b=110+(z-z0)*S;d.ellipse((a-2,b-2,a+2,b+2),fill=palette[category(r['kind'])])
 for i,(name,col) in enumerate(palette.items()):
  x=42+(i%3)*400;y=1540+(i//3)*32;d.ellipse((x,y+3,x+14,y+17),fill=col);d.text((x+22,y),name.title(),font=font(17),fill='white')
 im.save(path/'Aracaju_v3.3_location_map.png')
 # Four representative sample views from the actual original ground blocks.
 wanted=['street_name','business_sign','inferred_lamp','bus_shelter','bus_stop','crosswalk_stripe','inferred_waterfront_palm','utility_tower','bench']
 chosen=[r for k in wanted for r in samples if r['kind']==k][:6]
 if len(chosen)<6:chosen=(chosen+[r for r in samples if r not in chosen and r['kind']!='utility_wire'])[:6]
 im=Image.new('RGB',(1500,130+math.ceil(len(chosen)/2)*480),'#14242a');d=ImageDraw.Draw(im);d.text((30,20),'ARACAJU 1:1 | SAVED STREET CUTAWAYS',font=font(32,True),fill='white');d.text((30,65),'Original saved blocks + new model geometry at verified coordinates • offline rendering',font=font(19),fill='#b9d1da')
 for i,r in enumerate(chosen):
  x=24+(i%2)*740;y=110+(i//2)*480;d.rounded_rectangle((x,y,x+720,y+460),radius=10,fill='#263940')
  sx,sy,sz=map(math.floor,r['pos']);sy-=1 if r['kind']=='business_sign' else 0;origin=(sx,sy,sz);items=[]
  for a in range(-5,6):
   for c in range(-5,6):
    for h in range(-2,5):
     if h>=1 and (a>0 or c<-2):continue
     try:b=world.get(sx+a,sy+h,sz+c)
     except ValueError:continue
     if b in ('air','cave_air','void_air','light'):continue
     items.append(((a,h,c),(a+1,h+1,c+1),block_color(b)))
  for v in records:
   a,b,c=v['pos']
   if abs(a-sx)<5.5 and abs(c-sz)<5.5 and abs(b-sy)<4 and v['kind']!='utility_wire':items.extend(parts(v,geo,origin))
  render(d,items,(x+355,y+300),33 if r['kind']!='utility_tower' else 24)
  d.text((x+20,y+390),(r.get('text') or r['kind'].replace('_',' ').title())[:45],font=font(22,True),fill='white')
  d.text((x+20,y+426),f'Actual saved position: {sx}, {sy}, {sz}',font=font(17),fill='#b9d1da')
 im.save(path/'Aracaju_v3.3_saved_street_cutaways.png')
