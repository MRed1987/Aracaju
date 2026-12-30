"""Actual block-geometry overview and local cutaway, not a game client screenshot."""
import numpy as np,math
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
C={'air':(22,39,42),'calcite':(235,230,212),'polished_blackstone':(45,45,52),'polished_andesite':(141,140,133),'polished_diorite':(201,197,186),'smooth_stone':(174,172,166),'stone_bricks':(154,150,147),'cracked_stone_bricks':(133,131,129),'spruce_planks':(127,86,52),'dark_oak_planks':(87,58,40),'dark_oak_stairs':(87,58,40),'dark_oak_fence':(83,55,36),'sea_lantern':(169,230,204),'polished_blackstone_wall':(46,45,53),'polished_blackstone_slab':(48,47,51),'terracotta':(172,113,80),'azalea':(89,133,67),'flowering_azalea':(128,140,73),'glass':(138,181,190),'bookshelf':(142,104,72),'white_wool':(237,235,222),'yellow_wool':(241,201,60),'red_wool':(180,56,49),'cyan_wool':(48,143,153),'orange_wool':(219,125,47),'green_wool':(90,139,71),'blue_wool':(74,100,184)}
def color(s):
 if s in C:return C[s]
 for n,c in [('light_gray',(177,176,168)),('white',(240,236,221)),('yellow',(222,188,85)),('orange',(208,140,68)),('red',(171,83,56)),('light_blue',(123,175,196)),('blue',(93,137,176)),('cyan',(77,154,164)),('green',(94,133,81)),('brown',(133,92,65)),('gray',(95,99,103)),('black',(46,47,51))]:
  if s.startswith(n+'_'):return c
 for n,c in [('glass',(136,189,207)),('sandstone',(218,199,151)),('quartz',(236,232,218)),('terracotta',(174,104,75)),('brick',(156,90,75)),('planks',(143,102,64)),('log',(115,87,56)),('leaves',(83,133,73)),('grass',(83,133,73)),('water',(60,131,166)),('stone',(166,162,154))]:
  if n in s:return c
 return (157,150,137)
def font(size,bold=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
def top_map(a,after):
 v=a.v.copy();n=list(a.names);idx={x:i for i,x in enumerate(n)}
 if after:
  for (x,y,z),(b,p) in a.plan.items():
   if b not in idx:idx[b]=len(n);n.append(b)
   v[y-a.y0,z-a.z0,x-a.x0]=idx[b]
 top=np.max(np.where(v>0,np.arange(v.shape[0],dtype=np.int16)[:,None,None],-1),axis=0);zz,xx=np.indices(top.shape);return np.array([color(b) for b in n],np.uint8)[v[np.maximum(top,0),zz,xx]]
def overview(a,path):
 before,after=top_map(a,False),top_map(a,True)
 m=a.mask;zz,xx=np.where(m);z0,z1=max(0,zz.min()-6),min(m.shape[0],zz.max()+7);x0,x1=max(0,xx.min()-6),min(m.shape[1],xx.max()+7)
 im=Image.new('RGB',(1800,1020),'#1b3035');d=ImageDraw.Draw(im);title='Calçadões do Centro' if a.key=='calcadao' else 'Praça de Eventos do Mercado — northern open plaza'
 d.text((30,18),title+'  |  Aracaju v4.0',font=font(37,True),fill='white')
 d.text((30,68),'Actual saved blocks, orthographic top view · North up · unchanged surrounding blocks retained',font=font(21),fill='#b9d1da')
 for i,arr in enumerate((before,after)):
  d.text((35+i*890,108),'BEFORE · v3.9' if i==0 else 'AFTER · v4.0',font=font(25,True),fill='#f2e5ca')
  p=Image.fromarray(arr[z0:z1,x0:x1]);sc=min(840/p.width,800/p.height);p=p.resize((round(p.width*sc),round(p.height*sc)),Image.Resampling.NEAREST);im.paste(p,(35+i*890+(840-p.width)//2,145+(800-p.height)//2))
 d.text((30,975),'Block displays, text displays and living entities are omitted from this offline projection; not a client screenshot.',font=font(18),fill='#b9d1da');im.save(path)
def iso(im,box,a,x0,x1,z0,z1,y0,y1,after,cut=None,rotate=0):
 # The same physical voxels at each local sample; crop only for clarity.
 from design import AIR
 d=ImageDraw.Draw(im);X0,Y0,X1,Y1=box
 def R(x,z):
  x=x-x0;z=z-z0
  if rotate==1:return z,(x1-x0)-x
  if rotate==2:return (x1-x0)-x,(z1-z0)-z
  if rotate==3:return (z1-z0)-z,x
  return x,z
 def raw(x,y,z):
  X,Z=R(x,z);return X-.8*Z,.42*X+.46*Z-(y-y0)
 corners=[raw(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
 l,r=min(p[0] for p in corners),max(p[0] for p in corners);t,b=min(p[1] for p in corners),max(p[1] for p in corners)
 scale=min((X1-X0-20)/(r-l),(Y1-Y0-20)/(b-t));ox=(X0+X1-(l+r)*scale)/2;oy=(Y0+Y1-(t+b)*scale)/2
 def P(p):
  x,y=raw(*p);return ox+x*scale,oy+y*scale
 G=a.now if after else a.get
 def get(x,y,z):return G(x,y,z) if x0<=x<x1 and z0<=z<z1 and y0<=y<y1 and (cut is None or y<=cut) else 'air'
 f=[]
 for x in range(x0,x1):
  for z in range(z0,z1):
   for y in range(y0,y1):
    n=get(x,y,z)
    if n in AIR or n=='missing':continue
    c=color(n);h=.5 if n.endswith('_slab') else .7 if n.endswith('_stairs') else .1 if n.endswith('_carpet') else 1
    # Draw visible top and sides oriented to the viewing direction.
    top=[(x,y+h,z),(x+1,y+h,z),(x+1,y+h,z+1),(x,y+h,z+1)]
    if get(x,y+1,z) in AIR:f.append((top,c,1.08))
    edges=[((1,0),[(x+1,y,z),(x+1,y+h,z),(x+1,y+h,z+1),(x+1,y,z+1)]),((-1,0),[(x,y,z),(x,y+h,z),(x,y+h,z+1),(x,y,z+1)]),((0,1),[(x,y,z+1),(x,y+h,z+1),(x+1,y+h,z+1),(x+1,y,z+1)]),((0,-1),[(x,y,z),(x,y+h,z),(x+1,y+h,z),(x+1,y,z)])]
    wanted=[{(1,0),(0,1)},{(0,1),(-1,0)},{(-1,0),(0,-1)},{(0,-1),(1,0)}][rotate]
    for (dx,dz),pts in edges:
     if (dx,dz) in wanted and get(x+dx,y,z+dz) in AIR:f.append((pts,c,.77 if dx else .91))
 def depth(s):
  pts=s[0];return sum(sum(R(x,z))+.8*y for x,y,z in pts)/len(pts)
 for pts,c,k in sorted(f,key=depth):
  col=tuple(min(255,round(i*k)) for i in c);d.polygon([P(p) for p in pts],fill=col,outline=tuple(max(0,i-15) for i in col))
def detail(a,path):
 im=Image.new('RGB',(1800,1060),'#1b3035');d=ImageDraw.Draw(im)
 title='Commercial frontage & walkable interior' if a.key=='calcadao' else 'New market-square vendors & street furniture'
 d.text((30,20),title+' | v4.0',font=font(36,True),fill='white')
 if a.key=='calcadao':
  sh=max(a.shops,key=lambda s:s['width']*s['depth']);x,g,z=sh['front'];dx,dz=sh['inward'];rotate={(1,0):2,(-1,0):0,(0,1):2,(0,-1):0}[dx,dz]
  cells=sh['roomcells'];x0=min(X for X,Z in cells)-6;x1=max(X for X,Z in cells)+7;z0=min(Z for X,Z in cells)-7;z1=max(Z for X,Z in cells)+8
  # The facade and block-level cutaway, no simulated client screenshot.
  d.text((20,87),'BEFORE · Existing commercial shell',font=font(23),fill='#f2e5ca');d.text((900,87),'AFTER · Native glazed entrance and pavement',font=font(23),fill='#f2e5ca')
  iso(im,(15,125,890,550),a,x0,x1,z0,z1,g,g+9,False,rotate=rotate);iso(im,(900,125,1780,550),a,x0,x1,z0,z1,g,g+9,True,rotate=rotate)
  d.text((20,590),'GROUND FLOOR · cutaway of shelves, goods, lighting and clear aisle',font=font(23),fill='#f2e5ca')
  iso(im,(20,625,1780,1010),a,x0,x1,z0,z1,g,g+5,True,cut=g+2,rotate=rotate)
 else:
  o=next(o for o in a.objects if o['kind']=='stall');cells=o['cells'];x0=min(X for X,Z in cells)-8;x1=max(X for X,Z in cells)+9;z0=min(Z for X,Z in cells)-8;z1=max(Z for X,Z in cells)+9;g=o['ground']
  d.text((20,87),'BEFORE · open paved plaza',font=font(23),fill='#f2e5ca');d.text((900,87),'AFTER · original colorful vendor stalls',font=font(23),fill='#f2e5ca')
  iso(im,(15,125,890,550),a,x0,x1,z0,z1,g-1,g+7,False);iso(im,(900,125,1780,550),a,x0,x1,z0,z1,g-1,g+7,True)
  d.text((20,590),'CUTAWAY · merchandise counters and two-wide clear bypass',font=font(23),fill='#f2e5ca');iso(im,(20,625,1780,1010),a,x0,x1,z0,z1,g-1,g+4,True,cut=g+2)
 d.text((30,1024),'Actual stored block geometry at 1 m scale. Existing display objects and new text signage are not drawn.',font=font(18),fill='#b9d1da');im.save(path)
