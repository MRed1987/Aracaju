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
def render(w,old,D,work,overlay,arrivals):
 dst=overlay/'previews';dst.mkdir(exist_ok=True)
 es=old+[e for ls in w.entities.values() for e in ls]
 def view(name,bounds,az,el,caption):
  x0,x1,z0,z1,y0,y1=bounds;origin=np.array([x0,y0,z0]);size=(x1-x0,y1-y0,z1-z0)
  V=np.zeros(size,np.int16);names=['air'];lookup={'air':0}
  for cx in range(x0//16,(x1-1)//16+1):
   for cz in range(z0//16,(z1-1)//16+1):
    ch=w.chunk(cx,cz)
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
  W,H=1800,1280;scale=min((W-100)/(xx.max()-xx.min()),(H-155)/(yy.max()-yy.min()))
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
  dr.rectangle((0,H-90,W,H),fill=(28,49,44));dr.text((32,H-76),'ARUANÃ ECO PRAIA HOTEL  //  v2.9.0',font=font(31),fill=(245,244,222));dr.text((34,H-36),caption+'  •  Offline render of actual saved geometry; simplified materials',font=font(18),fill=(192,219,207))
  im.save(dst/f'Aracaju_v2.9_Aruana_{name}.png')
 view('aerial',(2800,2918,1610,1703,-1581,-1555),55,56,'Resort overview')
 view('pool',(2872,2906,1652,1683,-1581,-1560),45,39,'Pool and wet bar')
 if 'guestroom' in arrivals:
  # Open-top cutaway of a selected actual room, cropped for visibility.
  x,y,z=arrivals['guestroom'];view('guestroom_cutaway',(int(x)-5,int(x)+6,int(z)-5,int(z)+6,int(y)-1,int(y)+3),50,45,'Guestroom vicinity, cutaway')
