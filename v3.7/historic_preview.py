"""Draw true saved-world geometry plus additions; not a Minecraft client screenshot."""
import math,collections
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from audit import colors,LABELS
from historic_plan import entity_box,AIR
from historic_build import PALETTE
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',s)
def shade(c,f):return tuple(max(0,min(255,round(a*f))) for a in c)
def blockboxes(s):
 x0,x1,z0,z1=s.bounds; y0,z1o,x1o=s.y0,s.z0,s.x0
 # Clip to the actual verified model/park boundary, plus 1 m of context.
 for y,z,x in np.argwhere(s.v):
  X,Y,Z=x+x1o,y+y0,z+z1o
  if not (x0-1<=X<x1+1 and z0-1<=Z<z1+1 and Y>=s.g-1):continue
  name=str(s.names[s.v[y,z,x]])
  if name in AIR or name=='light':continue
  yield ((float(X),float(Y),float(Z)),(X+1,Y+1,Z+1),colors(name))
def oldboxes(s):
 x0,x1,z0,z1=s.bounds
 for e in s.ents:
  if e['id']!='minecraft:block_display':continue
  b=entity_box(e)
  if b and x0-2<=e['pos'][0]<=x1+2 and z0-2<=e['pos'][2]<=z1+2:yield (*b,colors(e.get('block','stone')))
def elevation(im,rect,s,side,boxes,yrange):
 x,y,w,h=rect;d=ImageDraw.Draw(im);x0,x1,z0,z1=s.bounds
 u0,u1=(z0-2,z1+2) if side in 'EW' else (x0-2,x1+2);y0,y1=yrange
 scale=min((w-28)/(u1-u0),(h-22)/(y1-y0))
 U=x+w/2;V=y+h/2;mid=(u0+u1)/2;ym=(y0+y1)/2
 def proj(a,b):
  u=(a[2],b[2]) if side in 'EW' else (a[0],b[0]);f=-1 if side in 'EN' else 1
  X1=U+f*(u[0]-mid)*scale;X2=U+f*(u[1]-mid)*scale
  return (min(X1,X2),V-(b[1]-ym)*scale,max(X1,X2),V-(a[1]-ym)*scale)
 def depth(b):
  a,c,_=b;return (c[0] if side=='E' else -a[0] if side=='W' else c[2] if side=='S' else -a[2])
 d.rounded_rectangle((x,y,x+w,y+h),radius=8,fill='#dce6e6')
 for a,b,c in sorted(boxes,key=depth):
  if b[1]<=y0 or a[1]>=y1:continue
  p=proj(a,b);d.rectangle(p,fill=c)
  if p[2]-p[0]>=5 and p[3]-p[1]>=5:d.line((p[0],p[1],p[2],p[1]),fill=shade(c,.90),width=1)
def iso(im,rect,boxes):
 x,y,w,h=rect;d=ImageDraw.Draw(im)
 # A fixed orthographic camera from the southeast; only actual geometry faces.
 def raw(p):return ((p[0]-p[2])*.866,(p[0]+p[2])*.43-p[1])
 corners=[raw(q) for a,b,_ in boxes for q in (a,b,(a[0],a[1],b[2]),(b[0],b[1],a[2]),(a[0],b[1],a[2]),(b[0],a[1],b[2]))]
 lo=np.min(corners,0);hi=np.max(corners,0);scale=min((w-30)/max(1,hi[0]-lo[0]),(h-22)/max(1,hi[1]-lo[1]));m=(lo+hi)/2
 def p(v):a,b=raw(v);return (x+w/2+(a-m[0])*scale,y+h/2+(b-m[1])*scale)
 d.rounded_rectangle((x,y,x+w,y+h),radius=7,fill='#dce6e6')
 for a,b,c in sorted(boxes,key=lambda q:(sum(q[0])+sum(q[1]))/2):
  X,Y,Z=a;A,B,C=b
  for f,factor in [([(A,Y,Z),(A,Y,C),(A,B,C),(A,B,Z)],.82), ([(X,Y,C),(A,Y,C),(A,B,C),(X,B,C)],.92), ([(X,B,Z),(A,B,Z),(A,B,C),(X,B,C)],1.08)]:
   d.polygon([p(v) for v in f],fill=shade(c,factor))
def previews(path,sites,records):
 path.mkdir(parents=True,exist_ok=True)
 im=Image.new('RGB',(1740,2300),'#142b30');d=ImageDraw.Draw(im)
 d.text((34,22),'ARACAJU 1:1  |  CENTRO HISTÓRICO',font=font(39,True),fill='white')
 d.text((35,76),'Before / after — actual saved blocks and historic display geometry • offline reconstruction',font=font(20),fill='#b9d1da')
 sides={'catedral':'E','palacio':'N','museu':'E','salvador':'S','alfandega':'W','fausto':'S'}
 for i,(k,s) in enumerate(sites.items()):
  rows=[r for r in records if r['site']==k];new=[(a,b,PALETTE[c]) for r in rows for a,b,c in r['parts']];old=list(blockboxes(s))+list(oldboxes(s));side=sides[k]
  # Park view is bounded to the monument and existing circular garden.
  if k=='fausto':
   cx,cz=s.info['point'];s.bounds=(int(cx-36),int(cx+36),int(cz-36),int(cz+36));old=[q for q in old if cx-36<=q[0][0]<cx+36 and cz-36<=q[0][2]<cz+36]
  y0=s.g-1;y1=max(q[1][1] for q in old+new)+1
  # The facade comparison deliberately excludes resource models from older releases which cannot be reconstructed from their origin alone.
  o=Image.new('RGB',(1740,760),'#142b30');dd=ImageDraw.Draw(o);dd.text((29,18),LABELS[k],font=font(33,True),fill='white');dd.text((29,65),f'{len(rows)} new models • {sum(len(r["parts"]) for r in rows)} original cuboids • existing block-display geometry retained',font=font(19),fill='#bdced2')
  for j,(b,lab) in enumerate(((old,'V3.6 / BEFORE'),(old+new,'V3.7 / AFTER'))):
   x=28+j*850;dd.text((x,110),lab,font=font(19,True),fill='white');elevation(o,(x,145,820,570),s,side,b,(y0,y1))
  dd.text((29,728),'Offline elevation reconstruction: saved blocks and block displays; previous item displays omitted from view.',font=font(15),fill='#bdced2')
  o.save(path/f'Aracaju_v3.7_{k}_comparison.png')
  y=110+i*360;d.text((32,y),LABELS[k],font=font(24,True),fill='white');d.text((32,y+35),f'{len(rows)} additions',font=font(17),fill='#bdced2')
  elevation(im,(32,y+62,820,280),s,side,old,(y0,y1));elevation(im,(879,y+62,820,280),s,side,old+new,(y0,y1))
 # Model atlas for visual verification of the original crafted objects.
 im.save(path/'Aracaju_v3.7_historic_comparison.png')
 examples=[];seen=set()
 for r in sorted(records,key=lambda r:-len(r['parts'])):
  if r['kind'] not in seen and len(examples)<18:examples.append(r);seen.add(r['kind'])
 atlas=Image.new('RGB',(1500,130+math.ceil(len(examples)/4)*255),'#142b30');dr=ImageDraw.Draw(atlas);dr.text((32,20),'CENTRO HISTÓRICO | DETAIL ATLAS',font=font(35,True),fill='white')
 dr.text((32,65),'Original placed geometry • not a game screenshot',font=font(19),fill='#bdced2')
 for i,r in enumerate(examples):
  x=24+(i%4)*370;y=110+(i//4)*255;b=[(a,c,PALETTE[m]) for a,c,m in r['parts']];iso(atlas,(x,y,350,195),b)
  dr.text((x,y+201),r['kind'].replace('_',' ').title()[:32],font=font(16,True),fill='white')
  dr.text((x,y+224),LABELS[r['site']][:40],font=font(14),fill='#b9d1da')
 atlas.save(path/'Aracaju_v3.7_detail_atlas.png')
