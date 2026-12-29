"""Orthographic renders of saved voxels and block displays (not game screenshots)."""
import math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from nbt import *
COLORS={'water':(38,168,195),'light_blue_concrete':(62,171,210),'cyan_concrete':(26,129,151),'grass_block':(86,132,64),'short_grass':(85,139,70),'tall_grass':(91,140,69),'moss_block':(86,125,55),'smooth_sandstone':(219,192,146),'cut_sandstone':(201,170,121),'sandstone':(193,166,116),'terracotta':(169,105,79),'white_terracotta':(195,153,132),'mud_bricks':(153,111,85),'mud_brick_slab':(151,109,84),'cut_sandstone_slab':(211,186,141),'orange_terracotta':(191,113,62),'brown_terracotta':(113,81,61),'red_terracotta':(164,76,59),'yellow_terracotta':(207,163,65),'stone_bricks':(130,131,122),'smooth_stone':(167,166,158),'polished_andesite':(143,145,139),'stone':(133,130,123),'light_gray_concrete':(177,178,173),'white_concrete':(237,235,222),'smooth_quartz':(241,237,226),'quartz_block':(238,232,218),'gray_concrete_powder':(98,100,103),'gray_concrete':(98,103,103),'spruce_planks':(143,101,63),'dark_oak_planks':(101,65,41),'dark_oak_log':(87,58,40),'jungle_log':(119,88,58),'stripped_jungle_log':(170,131,86),'white_wool':(244,239,222),'light_blue_wool':(125,194,214),'cyan_terracotta':(99,131,128),'green_terracotta':(102,123,71),'jungle_leaves':(46,114,64),'oak_leaves':(69,127,65),'mangrove_leaves':(51,105,66),'azalea_leaves':(68,134,69),'flowering_azalea_leaves':(99,135,84),'brown_stained_glass':(131,115,91),'gray_stained_glass':(123,143,147),'light_blue_stained_glass':(101,193,210),'shroomlight':(244,190,103),'black_concrete':(44,45,43),'sea_lantern':(202,239,217),'dirt':(128,96,65),'sand':(222,198,150),'iron_block':(209,214,209)}
def color(n):
 if n in COLORS:return COLORS[n]
 if 'leaves' in n or 'grass' in n:return (67,126,60)
 if 'glass' in n:return (134,178,182)
 if 'wood' in n or 'log' in n or 'planks' in n:return (135,94,58)
 if 'sandstone' in n:return (214,184,136)
 if 'terracotta' in n:return (170,119,90)
 if 'slab' in n:return (176,165,146)
 return (155,151,140)
CORNERS=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],float)
FACE=[(0,-1,[0,3,7,4]),(0,1,[1,5,6,2]),(1,-1,[0,4,5,1]),(1,1,[3,2,6,7]),(2,-1,[0,1,2,3]),(2,1,[4,7,6,5])]
def rot(q):
 x,y,z,w=q
 return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def render_one(w,bounds,az,el,caption):
 es=[]
 def view(name,bounds,az,el,caption):
  x0,x1,z0,z1,y0,y1=bounds;origin=np.array([x0,y0,z0]);size=(x1-x0,y1-y0,z1-z0)
  V=np.zeros(size,np.int16);names=['air'];lookup={'air':0}
  for cx in range(x0//16,(x1-1)//16+1):
   for cz in range(z0//16,(z1-1)//16+1):
    try:ch=w.chunk(cx,cz)
    except (ValueError,FileNotFoundError):continue
    for sy in range(y0//16,(y1-1)//16+1):
     if sy not in ch.sections:continue
     sec=ch.sections[sy];table=[]
     for b in sec.names:
      if b in AIR:b='air'
      if b not in lookup:lookup[b]=len(names);names.append(b)
      table.append(lookup[b])
     a,b=max(x0,cx*16),min(x1,cx*16+16);c,d=max(z0,cz*16),min(z1,cz*16+16);e,f=max(y0,sy*16),min(y1,sy*16+16)
     V[a-x0:b-x0,e-y0:f-y0,c-z0:d-z0]=np.array(table)[sec.decode()[e-sy*16:f-sy*16,c-cz*16:d-cz*16,a-cx*16:b-cx*16]].transpose(2,0,1)
  a,e=np.radians([az,el]);look=np.array([math.cos(a)*math.cos(e),math.sin(e),math.sin(a)*math.cos(e)])
  right=np.array([-math.sin(a),0,math.cos(a)]);up=np.cross(right,look)
  # project screen y invert; choose orthographic framing from bounding box.
  extent=CORNERS*np.array(size);xx=extent@right;yy=extent@up
  W,H=1200,820;scale=min((W-100)/(xx.max()-xx.min()),(H-155)/(yy.max()-yy.min()))
  def proj(p):return np.stack(((p@right-(xx.min()+xx.max())/2)*scale+W/2, -(p@up-(yy.min()+yy.max())/2)*scale+H/2-20),axis=-1)
  polys=[];light=np.array([-.45,.85,-.35]);light=light/np.linalg.norm(light)
  for axis,sign,idx in FACE:
   normal=np.eye(3)[axis]*sign
   if normal@look<=0:continue
   nb=np.roll(V,-sign,axis=axis);sl=[slice(None)]*3;sl[axis]=-1 if sign==1 else 0;nb[tuple(sl)]=0
   coords=np.argwhere((V!=0)&(nb==0));c=CORNERS[idx]
   for batch in np.array_split(coords,max(1,len(coords)//20000)):
    if not len(batch):continue
    pt=batch[:,None,:]+c[None,:,:];xy=proj(pt);depth=pt.mean(axis=1)@look;mat=V[tuple(batch.T)]
    shade=.69+.31*max(0,normal@light)
    for p,d,m in zip(xy,depth,mat):polys.append((float(d),p,tuple(int(v*shade) for v in color(names[m]))))
  for ent in es:
   if get(ent,'id')!='minecraft:block_display':continue
   p=listv(ent,'Pos')
   if not (x0-1<=p[0]<=x1+1 and y0<=p[1]<=y1 and z0-1<=p[2]<=z1+1):continue
   t=get(ent,'transformation');q=listv(t,'left_rotation');s=listv(t,'scale');tr=listv(t,'translation');q2=listv(t,'right_rotation')
   if not(len(q)==4 and len(s)==3 and len(tr)==3):continue
   pts=(rot(q)@((rot(q2)@CORNERS.T if len(q2)==4 else CORNERS.T)*np.array(s)[:,None])).T+np.array(tr)+np.array(p)-origin
   mat=get(get(ent,'block_state'),'Name').split(':')[-1]
   for axis,sign,idx in FACE:
    normal=rot(q)@(np.eye(3)[axis]*sign)
    if normal@look<=0:continue
    pt=pts[idx];shade=.69+.31*max(0,normal@light);polys.append((float(pt.mean(axis=0)@look),proj(pt),tuple(int(v*shade) for v in color(mat))))
  im=Image.new('RGB',(W,H),(236,242,231));dr=ImageDraw.Draw(im)
  for d,p,c in sorted(polys,key=lambda v:v[0]):dr.polygon([tuple(i) for i in p],fill=c)
  font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
  dr.rectangle((0,H-64,W,H),fill=(28,49,44));dr.text((20,H-48),caption,font=font(23),fill=(245,244,222))
  return im
 return view('architecture',bounds,az,el,caption)

def render(before,after,selected,work,overlay,rows,geoaudit):
 dst=overlay/'previews';dst.mkdir(exist_ok=True)
 # An equal-camera comparison, rendered from actual changed world data.
 for i,s in enumerate(selected[:3]):
  x,y,z=s['pos'];d=s.get('direction',0);az=d*90+28
  top=before.surf(x,z)[0];g=max(-1610,min(y-7,top-12));h=min(-1200,max(top+4,y+12))
  b=(x-15,x+16,z-15,z+16,g,h)
  a=render_one(before,b,az,36,'BEFORE  /  v2.9.0');c=render_one(after,b,az,36,'AFTER  /  v3.0.0')
  im=Image.new('RGB',(2400,920),(25,45,43));im.paste(a,(0,100));im.paste(c,(1200,100));dr=ImageDraw.Draw(im);font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
  dr.text((25,15),f"ARACAJU — ARCHITECTURAL REALISM   /   {i+1:02d}",font=font(31),fill=(246,242,219))
  dr.text((26,59),f"Actual saved blocks • same camera • {x}, {z} • simplified material render, not in-game screenshot",font=font(20),fill=(190,216,207))
  im.save(dst/f'Aracaju_v3.0_facades_{i+1}.png')
  before.reset();after.reset()
 # Complete region coverage map with real edit counts and measured tag matches.
 import math,csv
 mnx=min(r[0] for r in rows);mxx=max(r[0] for r in rows);mnz=min(r[1] for r in rows);mxz=max(r[1] for r in rows)
 cell=min(28,1100//(mxx-mnx+1),1250//(mxz-mnz+1));W=(mxx-mnx+1)*cell;H=(mxz-mnz+1)*cell
 im=Image.new('RGB',(W+150,H+235),(23,39,43));dr=ImageDraw.Draw(im);font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
 dr.text((35,22),'ARACAJU  /  v3.0',font=font(32),fill=(243,243,216));dr.text((36,63),'All saved region files • façade / roof edit density',font=font(19),fill=(187,212,205))
 for r in rows:
  x,z=r[:2];v=sum(r[7:11]);n=min(1.,math.log1p(v)/math.log(6000))
  c=(44,61,65) if not v else (int(60+100*n),int(95+110*n),int(84+65*n))
  a=65+(x-mnx)*cell;b=112+(z-mnz)*cell;dr.rectangle((a,b,a+cell-1,b+cell-1),fill=c)
 for r in csv.DictReader(open(geoaudit)):
  if r['match']!='high_confidence':continue
  x=65+(float(r['x'])/512-mnx)*cell;z=112+(float(r['z'])/512-mnz)*cell;dr.point((round(x),round(z)),fill=(249,213,122))
 dr.text((65,H+132),'Dark: scanned without qualifying edits   |   green: exterior edits',font=font(17),fill=(202,222,215));dr.text((65,H+162),'Gold: high-confidence matches to OSM tagged footprints',font=font(17),fill=(249,213,122))
 im.save(dst/'Aracaju_v3.0_citywide_architecture.png')
