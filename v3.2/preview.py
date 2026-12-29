"""Offline geometry views, explicitly not Minecraft screenshots."""
from PIL import Image,ImageDraw,ImageFont
from models import COLORS
import math
def font(n,b=False):
 return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def shade(c,v):return tuple(round(i*v) for i in c)
def render(draw,parts,center,scale):
 # Camera on positive X, negative Z; painter by cuboid face depth.
 faces=[]
 def proj(x,y,z):return center[0]+(x+z)*scale*.866,center[1]+(x-z)*scale*.43-y*scale
 for p,q,c in parts:
  x,y,z=p;X,Y,Z=q
  for face,m in [([(x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)],1.0),([(X,y,z),(X,Y,z),(X,Y,Z),(X,y,Z)],.76),([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)],.87)]:
   depth=sum(a-c for a,b,c in face)/4+sum(b for a,b,c in face)/4*.35
   faces.append((depth,face,shade(c,m)))
 for _,f,c in sorted(faces,key=lambda v:v[0]):
  draw.polygon([proj(*v) for v in f],fill=c)
def transform(r,geo,origin):
 sx,sy,sz=r['pos'];t=math.radians([90,0,-90,180][r['d']]);c,s=math.cos(t),math.sin(t)
 for p in geo[r['model']]['parts']:
  a,b=p['from'],p['to'];pts=[(c*x+s*z+sx-origin[0],y+sy-origin[1],-s*x+c*z+sz-origin[2]) for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]
  yield tuple(min(t[i] for t in pts) for i in range(3)),tuple(max(t[i] for t in pts) for i in range(3)),COLORS[p['material']]
def blockcolor(b):
 colors={'white':(219,219,211),'light_gray':(166,165,161),'gray':(109,110,109),'brown':(133,95,67),'yellow':(216,178,78),'red':(154,75,60),'blue':(75,107,148),'green':(100,136,92),'orange':(197,126,69),'pink':(196,134,147),'cyan':(70,139,145),'black':(61,62,60)}
 for k,c in colors.items():
  if b.startswith(k+'_'):return c
 if 'planks' in b or 'wood' in b or 'bookshelf' in b:return (166,125,83)
 if 'glass' in b:return (155,203,212)
 if 'sand' in b:return (210,193,154)
 if 'brick' in b:return (163,99,77)
 return (170,170,165)
def previews(path,world,geo,records,samples):
 path.mkdir(parents=True,exist_ok=True)
 im=Image.new('RGB',(1500,1900),'#14242a');d=ImageDraw.Draw(im);d.text((36,25),'ARACAJU 1:1 | INTERIOR MODEL COLLECTION',font=font(34,True),fill='white');d.text((36,76),'Original resource-pack geometry • offline model render, not a game screenshot',font=font(22),fill='#b9d1da')
 for i,(name,g) in enumerate(geo.items()):
  x=30+(i%5)*294;y=125+(i//5)*250;d.rounded_rectangle((x,y,x+280,y+235),radius=10,fill='#263940');parts=[(p['from'],p['to'],COLORS[p['material']]) for p in g['parts']];render(d,parts,(x+140,y+165),67)
  d.text((x+12,y+201),name.replace('_',' ').title(),font=font(17,True),fill='white')
 im.save(path/'Aracaju_v3.2_model_atlas.png')
 # Actual original block positions + actual accepted furniture locations. Roof/front omitted.
 chosen=[r for k in ('residential','restaurant','food_shop','education','hotel','office') for r in samples if r['category']==k][:4]
 if len(chosen)<4:chosen=(chosen+[r for r in samples if r not in chosen])[:4]
 im=Image.new('RGB',(1500,1190),'#14242a');d=ImageDraw.Draw(im);d.text((36,22),'ARACAJU 1:1 | VALIDATED INTERIOR CUTAWAYS',font=font(32,True),fill='white');d.text((36,68),'Saved-world blocks and new models at their real coordinates • roofs/front omitted • offline render',font=font(19),fill='#b9d1da')
 for i,r in enumerate(chosen):
  x=25+(i%2)*740;y=110+(i//2)*530;d.rounded_rectangle((x,y,x+720,y+510),radius=10,fill='#263940')
  sx,sy,sz=map(math.floor,r['pos']);origin=(sx,sy,sz);parts=[]
  for a in range(-4,5):
   for c in range(-4,5):
    for h in range(-1,3):
     if h>=0 and (a>0 or c< -2):continue
     try:b=world.get(sx+a,sy+h,sz+c)
     except ValueError:continue
     if b in ('air','cave_air','void_air','light'):continue
     parts.append(((a,h,c),(a+1,h+1,c+1),blockcolor(b)))
  for v in records:
   a,b,c=v['pos']
   if b==sy and abs(a-sx)<4.5 and abs(c-sz)<4.5:parts.extend(transform(v,geo,origin))
  render(d,parts,(x+358,y+285),39)
  d.text((x+20,y+420),r['category'].replace('_',' ').title()+' | '+r['model'].replace('_',' '),font=font(23,True),fill='white')
  d.text((x+20,y+459),f'Saved position: {sx}, {sy}, {sz}',font=font(19),fill='#b9d1da')
 im.save(path/'Aracaju_v3.2_saved_room_cutaways.png')
