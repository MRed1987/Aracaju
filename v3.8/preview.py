"""Offline isometric previews of actual block states and generated detail geometry, not client screenshots."""
from PIL import Image,ImageDraw,ImageFont
import math
from collections import defaultdict
def color(n):
 if n in ('air','light','cave_air','void_air'):return (24,35,41)
 for s,c in [('light_gray_stained_glass',(117,155,163)),('light_blue_stained_glass',(86,151,192)),('glass',(146,182,193)),('white_concrete',(236,235,222)),('quartz',(237,231,211)),('sandstone',(224,210,177)),('red_terracotta',(167,99,77)),('brick',(167,102,79)),('diorite',(184,181,172)),('dark_oak',(87,58,43)),('birch',(211,189,147)),('red_carpet',(142,41,43)),('gold',(234,189,59)),('pink',(195,157,150)),('terracotta',(175,143,127)),('grass',(108,139,92)),('leaves',(73,121,68)),('stone',(168,170,165)),('gray',(112,118,120)),('sea_lantern',(177,222,215)),('lightning_rod',(180,114,71))]:
  if s in n:return c
 return (160,156,145)
def font(s):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
def scene(im,box,blocks,b,parts=(),cut=None):
 d=ImageDraw.Draw(im);X0,Y0,X1,Y1=box;W=b.w;D=b.d;g=b.ground
 def raw(p):
  x,y,z=p;x-=b.x0;y-=g;z-=b.z0
  return x-.78*z, .42*x+.48*z-y
 ext=[raw((x,y,z)) for x in (b.x0,b.x1) for z in (b.z0,b.z1) for y in (g,g+max(8,max((p[1]-g for p in blocks),default=8)+1))]
 u0=min(x for x,y in ext);u1=max(x for x,y in ext);v0=min(y for x,y in ext);v1=max(y for x,y in ext)
 sc=min((X1-X0-35)/(u1-u0),(Y1-Y0-25)/(v1-v0))
 def P(p):
  x,y=raw(p);return (X0+(X1-X0-(u1-u0)*sc)/2+(x-u0)*sc,Y0+(Y1-Y0-(v1-v0)*sc)/2+(y-v0)*sc)
 faces=[]
 def cub(a,bb,c,show=(True,True,True)):
  x,y,z=a;X,Y,Z=bb
  for enabled,pts,f in zip(show,[[(x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)],[(X,y,z),(X,Y,z),(X,Y,Z),(X,y,Z)],[(x,y,Z),(x,Y,Z),(X,Y,Z),(X,y,Z)]],[1.08,.76,.93]):
   if enabled:faces.append((sum((q[0]+q[1]*.8+q[2]) for q in pts)/4,pts,tuple(min(255,int(i*f)) for i in c)))
 for (x,y,z),n in blocks.items():
  if cut is not None and y>g+cut:continue
  if n in ('air','cave_air','void_air','light'):continue
  show=tuple(nei not in blocks or blocks[nei] in ('air','light','cave_air','void_air') or (cut is not None and nei[1]>g+cut) for nei in [(x,y+1,z),(x+1,y,z),(x,y,z+1)])
  h=.08 if 'carpet' in n else .7 if 'stairs' in n else 1
  if any(show):cub((x,y,z),(x+1,y+h,z+1),color(n),show)
 if cut is None:
  from ornaments import PALETTE
  for r in parts:
   for a,bb,c in r['parts']:cub(a,bb,PALETTE[c])
 for order,pts,col in sorted(faces,key=lambda v:v[0]):
  d.polygon([P(x) for x in pts],fill=col,outline=tuple(max(0,i-15) for i in col))
def render(path,b,before,after,details,title):
 im=Image.new('RGB',(1800,1020),'#1b3035');d=ImageDraw.Draw(im);d.text((28,20),title+' — v3.8.0',font=font(38),fill='white')
 d.text((30,70),'Actual saved blocks • reconstructed physical geometry • original facade relief',font=font(19),fill='#b9d1da')
 for x,lab in [(20,'BEFORE  /  v3.7 physical blocks only'),(900,'AFTER  /  v3.8 physical blocks + new relief')]:d.text((x+12,115),lab,font=font(21),fill='#f2e5ca')
 scene(im,(20,145,890,670),before,b);scene(im,(900,145,1780,670),after,b,details)
 d.text((25,695),'AFTER  /  ground floor cutaway: real walkable space',font=font(21),fill='#f2e5ca');scene(im,(20,730,890,1004),after,b,cut=3)
 d.text((930,735),'Native structure, actual door openings and furnishings.',font=font(23),fill='white')
 d.text((930,785),'Offline geometry render; not a Minecraft client screenshot.',font=font(18),fill='#b9d1da')
 d.text((930,835),'The earlier misplaced decorative displays are not included\nin the BEFORE block-only view.',font=font(18),fill='#b9d1da')
 im.save(path)
