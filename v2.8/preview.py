"""Offline diagnostic render of actual saved geometry; no fabricated screenshots."""
from pathlib import Path
import sys,math,collections
from PIL import Image,ImageDraw,ImageFont
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v2.4'))
from nbt import *
class Saved(World):
 def __init__(self,src,built=None):super().__init__(src.parent);self.src=src;self.built=built
 def region(self,cx,cz,kind='region'):
  n=f'r.{cx//32}.{cz//32}.mca'
  return self.built/n if self.built and (self.built/n).exists() else self.src/n
 def get(self,x,y,z):
  try:return super().get(x,y,z)
  except ValueError:return 'air'
def font(n,bold=False):
 p='/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf'
 try:return ImageFont.truetype(p,n)
 except OSError:return ImageFont.load_default()
PAL={'white_concrete':(222,221,214),'light_gray_concrete':(180,184,184),'gray_concrete':(101,107,112),'red_concrete':(157,50,45),'white_wool':(231,231,223),'cyan_wool':(28,139,145),'red_wool':(171,43,44),'dark_oak_stairs':(84,58,39),'dark_oak_slab':(84,58,39),'spruce_stairs':(145,102,65),'oak_stairs':(168,129,79),'smooth_quartz':(234,231,221),'smooth_stone':(177,181,183),'bookshelf':(151,117,78),'cauldron':(68,76,80),'potted_fern':(46,111,59),'light_gray_stained_glass':(166,209,221),'stone':(123,128,129),'grass_block':(83,141,80),'sand':(224,211,162),'water':(43,137,176),'stone_bricks':(159,157,150),'orange_terracotta':(176,96,59),'terracotta':(170,108,88),'polished_andesite':(172,174,175),'oak_planks':(180,138,88),'spruce_planks':(138,97,62),'sandstone':(215,195,147),'bricks':(158,91,75),'cyan_carpet':(36,135,150),'oak_slab':(175,133,82)}
def col(n):
 if n in PAL:return PAL[n]
 for substr,c in [('glass',(166,212,222)),('leaves',(73,126,64)),('grass',(83,141,80)),('carpet',(148,115,91)),('stairs',(163,133,94)),('wood',(138,99,65)),('planks',(151,118,73)),('sand',(212,193,145)),('concrete',(182,184,179)),('terracotta',(167,116,91)),('wool',(206,199,186))]:
  if substr in n:return c
 return (145,149,150)
def shade(c,f):return tuple(max(0,min(255,round(v*f))) for v in c)
def iso_panel(im,x0,y0,world,center):
 d=ImageDraw.Draw(im);cx,cy,cz=center
 # Cut away roof and front wall; retain exact blocks in a fixed 15x15 footprint.
 # Full blocks, stair and slab heights are approximated only for the illustration.
 size=15;scale=19; origin=(x0+360,y0+95)
 def proj(x,y,z):return (origin[0]+(x-z)*scale,origin[1]+(x+z)*scale*.46-y*scale*.9)
 vox=[]
 for x in range(size):
  for z in range(size):
   for y in range(3):
    gx,gz=cx+x-7,cz+z-7;n=world.get(gx,cy-1+y,gz)
    if n in AIR or n=='light':continue
    if y>0 and (x==size-1 or z==size-1):continue
    # Keep a wall's lower edge in the cutaway, except the camera-facing edges.
    ht=.15 if n.endswith('_carpet') else .55 if n.endswith('_stairs') or n.endswith('_slab') else .73 if n.startswith('potted_') else 1
    vox.append((x,z,y,n,ht))
 for x,z,y,n,h in sorted(vox,key=lambda a:(a[0]+a[1],a[2],a[0])):
  c=col(n);p=[proj(x,y+h,z),proj(x+1,y+h,z),proj(x+1,y+h,z+1),proj(x,y+h,z+1)]
  d.polygon([p[1],proj(x+1,y,z),proj(x+1,y,z+1),p[2]],fill=shade(c,.74),outline=shade(c,.56))
  d.polygon([p[2],proj(x+1,y,z+1),proj(x,y,z+1),p[3]],fill=shade(c,.86),outline=shade(c,.64))
  d.polygon(p,fill=c,outline=shade(c,.81))
def render(work,src,built,visits,out):
 out.mkdir(parents=True,exist_ok=True)
 a,b=Saved(src),Saved(src,built)
 # Use three actual improved interiors in different themes/districts.
 selected=visits[:3]
 im=Image.new('RGB',(1540,170+len(selected)*440),'#0c1822');d=ImageDraw.Draw(im)
 d.text((44,26),'ARACAJU  /  CITYWIDE RENEWAL',font=font(34,True),fill='#f0eee3')
 d.text((45,77),'Actual saved blocks • 15 × 15 m floor cutaways • roof omitted for visibility',font=font(21),fill='#90a9bc')
 d.text((45,123),'BEFORE  ·  v2.7',font=font(20,True),fill='#aabecb');d.text((815,123),'AFTER  ·  v2.8',font=font(20,True),fill='#83d6b1')
 for i,v in enumerate(selected):
  y=165+i*440;d.rounded_rectangle((24,y,748,y+420),radius=15,fill='#182a36');d.rounded_rectangle((792,y,1516,y+420),radius=15,fill='#182a36')
  at=(v['x'],v['y'],v['z']);iso_panel(im,24,y-5,a,at);iso_panel(im,792,y-5,b,at)
  d.text((43,y+378),f"{v['theme'].title()} • {v['x']}, {v['y']}, {v['z']}",font=font(19),fill='#dce7e9')
  d.text((811,y+378),f"{v['area']} m² detected floor • {v['added']} new furnishings",font=font(19),fill='#dce7e9')
 im.save(out/'Aracaju_v2.8_interior_before_after.png')
 # Coverage map: all original terrain regions and newly edited region counts.
 rows=[list(map(int,l.split())) for l in (built/'regional_audit.tsv').read_text().splitlines()]
 minx=min(r[0] for r in rows);maxx=max(r[0] for r in rows);minz=min(r[1] for r in rows);maxz=max(r[1] for r in rows)
 cell=min(28,1100//max(1,maxx-minx+1),1200//max(1,maxz-minz+1));W=(maxx-minx+1)*cell;H=(maxz-minz+1)*cell
 im=Image.new('RGB',(W+104,H+225),'#0b1821');d=ImageDraw.Draw(im)
 d.text((45,25),'CITYWIDE AUDIT',font=font(32,True),fill='#f2ede1')
 d.text((45,76),'Every 512 × 512 m original terrain region',font=font(18),fill='#95aeb8')
 for r in rows:
  x,z=r[:2];n=r[9]+r[10]+r[11];v=min(1,math.log1p(n)/math.log(15001))
  c=(38,62,77) if not n else (round(45+40*v),round(105+126*v),round(100+66*v))
  x0=50+(x-minx)*cell;z0=125+(z-minz)*cell;d.rectangle((x0,z0,x0+cell-1,z0+cell-1),fill=c)
 for v in visits:
  x=50+(v['x']/512-minx)*cell;z=125+(v['z']/512-minz)*cell
  d.ellipse((x-3,z-3,x+3,z+3),fill='#ffe28e',outline='#11202b')
 yy=140+H;d.rectangle((50,yy,74,yy+22),fill='#263e4d');d.text((85,yy),'Scanned, no eligible edits',font=font(17),fill='#daebeb');d.rectangle((50,yy+34,74,yy+56),fill='#55e7a6');d.text((85,yy+34),'Edited areas (brighter = more changes)',font=font(17),fill='#daebeb')
 im.save(out/'Aracaju_v2.8_coverage.png')
