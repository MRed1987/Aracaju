"""Offline isometric previews of actual block states and generated detail geometry, not client screenshots."""
from PIL import Image,ImageDraw,ImageFont
import math
from collections import defaultdict
def color(n):
 if n in ('air','light','cave_air','void_air'):return (24,35,41)
 for s,c in [('light_gray_stained_glass',(117,155,163)),('light_blue_stained_glass',(86,151,192)),('blue_stained_glass',(74,112,164)),('glass',(146,182,193)),('white_concrete',(236,235,222)),('quartz',(237,231,211)),('calcite',(222,218,200)),('bookshelf',(136,93,57)),('sandstone',(224,210,177)),('red_terracotta',(167,99,77)),('brick',(167,102,79)),('diorite',(184,181,172)),('dark_oak',(87,58,43)),('birch',(211,189,147)),('red_carpet',(142,41,43)),('gold',(234,189,59)),('pink',(195,157,150)),('terracotta',(175,143,127)),('grass',(108,139,92)),('leaves',(73,121,68)),('stone',(168,170,165)),('gray',(112,118,120)),('sea_lantern',(177,222,215)),('lightning_rod',(180,114,71))]:
  if s in n:return c
 return (160,156,145)
def font(s):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
def scene(im,box,blocks,b,parts=(),cut=None):
 d=ImageDraw.Draw(im);X0,Y0,X1,Y1=box;W=b.w;D=b.d;g=b.ground
 def raw(p):
  x,y,z=p;x-=b.x0;y-=g;z-=b.z0
  return x-.78*z, .42*x+.48*z-y
 ext=[raw((x,y,z)) for x in (b.x0,b.x1) for z in (b.z0,b.z1) for y in (g-1,g+max(4,cut if cut is not None else max((p[1]-g for p in blocks),default=8)+1))]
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
def oriented(b,blocks,records):
 # Rotate actual block coordinates to show the documented street-facing elevation.
 # The renderer uses +Z viewing direction; east/west are treated symmetrically.
 from types import SimpleNamespace
 def block(p):
  x,y,z=p;u,v=b.local(x,z);return u,y,b.d-1-v
 def corner(p):
  x,y,z=p
  return ((z-b.z0) if b.east else (b.z1-z),y,(x-b.x0) if b.east else (b.x1-x))
 bb={block(p):n for p,n in blocks.items()}
 rr=[]
 for r in records:
  parts=[]
  for a,h,c in r['parts']:
   A=corner(a);H=corner(h);parts.append(([min(i,j) for i,j in zip(A,H)],[max(i,j) for i,j in zip(A,H)],c))
  rr.append({'parts':parts})
 loX=min(x for x,y,z in bb);hiX=max(x for x,y,z in bb)+1;loZ=min(z for x,y,z in bb);hiZ=max(z for x,y,z in bb)+1
 return SimpleNamespace(x0=loX,x1=hiX,z0=loZ,z1=hiZ,ground=b.ground,w=hiX-loX,d=hiZ-loZ),bb,rr
def render(path,b,before,after,details,title):
 im=Image.new('RGB',(1800,1140),'#1b3035');d=ImageDraw.Draw(im);d.text((28,20),title+' — v3.9.0',font=font(38),fill='white')
 d.text((30,70),'Actual saved blocks • reconstructed physical geometry • original facade relief',font=font(19),fill='#b9d1da')
 for x,lab in [(20,'BEFORE  /  v3.8 physical blocks only'),(900,'AFTER  /  v3.9 physical blocks + new relief')]:d.text((x+12,115),lab,font=font(21),fill='#f2e5ca')
 B,b0,_=oriented(b,before,[]);A,a0,r=oriented(b,after,details)
 scene(im,(20,145,890,660),b0,B);scene(im,(900,145,1780,660),a0,A,r)
 d.text((25,690),'GROUND FLOOR  /  cutaway of working entrance and furnishings',font=font(19),fill='#f2e5ca')
 # Cut at upper floor for the lower showroom; preserve underlying support.
 scene(im,(20,730,890,1080),a0,A,cut=3)
 d.text((930,690),'UPPER LEVEL  /  real floors and circulation',font=font(19),fill='#f2e5ca')
 upper={p:n for p,n in a0.items() if p[1]>=b.ground+7}
 scene(im,(900,730,1780,1080),upper,A,cut=10)
 d.text((28,1101),'Offline geometry render, not a Minecraft client screenshot. Previous decorative display entities omitted from BEFORE.',font=font(17),fill='#b9d1da')
 im.save(path)

def facade(path,b,after,details,title):
 """Front elevation and an unobstructed view, cropped to the mapped building."""
 from ornaments import PALETTE
 im=Image.new('RGB',(1800,1120),'#1b3035');d=ImageDraw.Draw(im)
 d.text((30,20),title+' — reconstructed street facade',font=font(38),fill='white')
 d.text((30,76),'Actual block and relief geometry · cropped to the mapped footprint',font=font(20),fill='#b9d1da')
 focus={p:n for p,n in after.items() if p[::2] in b.cols}
 A,a0,r=oriented(b,focus,details)
 # The visible front face is selected by depth, so open portals show the actual space behind them.
 d.text((30,123),'FRONTAL ELEVATION',font=font(23),fill='#f2e5ca')
 maxh=max(y-b.ground+1 for x,y,z in a0);minh=-1
 sc=min(1700/b.w,460/(maxh-minh));ox=(1800-b.w*sc)/2;oy=163+maxh*sc
 def rect(u,h,U,H):
  return (ox+u*sc,oy-H*sc,ox+U*sc,oy-h*sc)
 faces=[]
 for (u,y,z),n in a0.items():
  faces.append((z+1,u,y-b.ground,u+1,y-b.ground+1,color(n),True))
 for s in r:
  for a,h,c in s['parts']:
   faces.append((h[2],a[0],a[1]-b.ground,h[0],h[1]-b.ground,PALETTE[c],False))
 for depth,u,y,U,Y,c,block in sorted(faces,key=lambda item:item[0]):
  d.rectangle(rect(u,y,U,Y),fill=c,outline=tuple(max(0,i-18) for i in c) if block else None)
 d.text((30,673),'OBLIQUE BUILDING VIEW',font=font(23),fill='#f2e5ca')
 scene(im,(20,710,1780,1070),a0,A,r)
 d.text((30,1088),'Offline geometry render, not a Minecraft client screenshot. Neighboring blocks omitted only in this view.',font=font(18),fill='#b9d1da')
 im.save(path)
