"""Actual block-geometry overview and local cutaway, not a game client screenshot."""
import numpy as np,math
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
C={'lantern':(235,174,70),'oak_stairs':(183,139,82),'oak_planks':(180,140,85),'spruce_slab':(124,88,52),'hay_block':(181,153,54),'melon':(119,163,53),'pumpkin':(218,119,38),'air':(22,39,42),'calcite':(235,230,212),'deepslate_tiles':(57,56,60),'deepslate_tile_slab':(57,56,60),'polished_deepslate':(74,70,72),'blue_stained_glass':(82,137,190),'magenta_concrete':(191,55,180),'lime_concrete':(132,207,54),'yellow_concrete':(246,209,43),'orange_concrete':(230,107,32),'light_blue_concrete':(55,159,211),'red_concrete':(181,42,45),'white_concrete':(240,240,226),'water':(51,125,179),'brain_coral_block':(203,87,152),'prismarine':(85,163,148),'prismarine_bricks':(80,144,135),'dark_prismarine':(41,95,84),'polished_blackstone':(45,45,52),'polished_andesite':(141,140,133),'polished_diorite':(201,197,186),'smooth_stone':(174,172,166),'stone_bricks':(154,150,147),'cracked_stone_bricks':(133,131,129),'spruce_planks':(127,86,52),'dark_oak_planks':(87,58,40),'dark_oak_stairs':(87,58,40),'dark_oak_fence':(83,55,36),'sea_lantern':(169,230,204),'polished_blackstone_wall':(46,45,53),'polished_blackstone_slab':(48,47,51),'terracotta':(172,113,80),'azalea':(89,133,67),'flowering_azalea':(128,140,73),'glass':(138,181,190),'bookshelf':(142,104,72),'white_wool':(237,235,222),'yellow_wool':(241,201,60),'red_wool':(180,56,49),'cyan_wool':(48,143,153),'orange_wool':(219,125,47),'green_wool':(90,139,71),'blue_wool':(74,100,184)}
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
LABELS={'feira':'Feira do Turista','cultura':'Centro de Cultura e Arte J. Inácio','passarela':'Passarela do Artesanato'}
def overview(a,path):
 im=Image.new('RGB',(1800,1020),'#1b3035');d=ImageDraw.Draw(im);g=a.g
 d.text((30,18),LABELS[a.key]+'  |  Aracaju v4.3',font=font(36,True),fill='white')
 d.text((30,70),'Actual ground-floor blocks · roof removed in illustration only · North up',font=font(22),fill='#b9d1da')
 def arr(after):
  z,x=np.indices(a.mask.shape);v=a.v.copy();n=list(a.names);ind={b:i for i,b in enumerate(n)}
  if after:
   for (X,Y,Z),(b,p) in a.plan.items():
    if b not in ind:ind[b]=len(n);n.append(b)
    v[Y-a.y0,Z-a.z0,X-a.x0]=ind[b]
  # Best view of the actual furniture: cut above the counter, below the roof.
  view=v[g-a.y0:g-a.y0+3];top=np.max(np.where(view>0,np.arange(3)[:,None,None],-1),axis=0);p=np.array([color(b) for b in n],np.uint8)[view[np.maximum(top,0),z,x]]
  p[~a.mask]=np.round(.38*p[~a.mask]+.62*np.array([25,40,44])).astype(np.uint8)
  return p
 for i in range(2):
  p=Image.fromarray(arr(bool(i)));sc=min(840/p.width,785/p.height);p=p.resize((round(p.width*sc),round(p.height*sc)),Image.Resampling.NEAREST);im.paste(p,(35+i*890+(840-p.width)//2,150+(785-p.height)//2))
  d.text((35+i*890,108),'BEFORE · v4.2' if i==0 else 'AFTER · v4.3',font=font(25,True),fill='#f2e5ca')
 d.text((30,975),'Block displays and native text displays omitted; not a Minecraft client screenshot.',font=font(18),fill='#b9d1da');im.save(path)
def detail(a,path):
 im=Image.new('RGB',(1800,1020),'#1b3035');d=ImageDraw.Draw(im);g=a.g
 d.text((30,20),LABELS[a.key]+' — furnished public interiors',font=font(32,True),fill='white')
 d.text((30,65),'Native blocks, original walls and actual visitor floor; roof removed for cutaway',font=font(21),fill='#b9d1da')
 # Two distinct clustered areas in the actual final plan; before/after top plan is separate.
 from scipy.ndimage import uniform_filter
 weights=np.zeros(a.mask.shape,np.float32)
 for (x,y,z),(b,p) in a.plan.items():
  if g<y<=g+4:weights[z-a.z0,x-a.x0]+=1
 for i in range(2):
  if i==0:
   w=uniform_filter(weights,size=30);zz,xx=np.unravel_index(np.argmax(w),w.shape);z,x=int(zz)+a.z0,int(xx)+a.x0;center=(x,z)
  else:
   o=max(a.objects,key=lambda o:math.hypot(o['cells'][0][0]-center[0],o['cells'][0][1]-center[1]))
   x,z=o['cells'][0];zz,xx=z-a.z0,x-a.x0
  x0,x1=max(a.x0,x-18),min(a.x1,x+19);z0,z1=max(a.z0,z-18),min(a.z1,z+19)
  d.text((20+i*890,110),'Native craft / exhibit area' if i==0 else 'Second furnished public area',font=font(24,True),fill='#f2e5ca')
  iso(im,(15+i*890,150,890+i*890,940),a,x0,x1,z0,z1,g,g+5,True,cut=g+4,rotate=1 if i==0 else 0)
  weights[max(0,zz-27):zz+28,max(0,xx-27):xx+28]=0
 d.text((30,968),'Stored-block projection (not a client screenshot); existing and new text/item display entities not rendered.',font=font(19),fill='#b9d1da');im.save(path)
