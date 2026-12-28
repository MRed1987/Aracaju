from nbt import *
from PIL import Image,ImageDraw
W=World('package/saves/Aracaju Ultimate')
x0,x1,z0,z1=5840,6070,-12010,-11570
names=collections.Counter();A=np.zeros((z1-z0,x1-x0),dtype=np.int16);B=np.empty(A.shape,object)
for z in range(z0,z1):
 for x in range(x0,x1):
  y,n=W.top(x,z); A[z-z0,x-x0]=y;B[z-z0,x-x0]=n;names[n]+=1
print(names)
np.savez('top.npz',heights=A,names=B,x0=x0,z0=z0)
colors={'water':(30,100,140),'gray_concrete':(100,100,100),'gray_concrete_powder':(110,110,110),'black_concrete':(44,44,44),'light_gray_concrete':(178,173,165),'light_gray_concrete_powder':(188,183,175),'smooth_sandstone':(239,219,168),'grass_block':(81,144,82),'sand':(213,190,130),'orange_terracotta':(186,86,40),'yellow_terracotta':(225,170,50),'white_concrete':(250,248,232),'stone_bricks':(130,130,130),'stone':(122,130,138),'red_terracotta':(140,67,48),'red_concrete':(170,35,30),'spruce_planks':(107,73,45),'cobblestone':(143,141,137),'gold_block':(255,215,0)}
im=Image.new('RGB',(x1-x0,z1-z0));p=im.load()
for z in range(z1-z0):
 for x in range(x1-x0):
  n=B[z,x];c=colors.get(n,(100,130,100) if 'leaves' in n else (154,150,149));h=A[z,x]; shade=.8+np.clip((h+1580)/36,-.25,.25)
  p[x,z]=tuple(min(255,max(0,int(t*shade))) for t in c)
im=im.resize((im.width*3,im.height*3));d=ImageDraw.Draw(im)
for x in range(5840,6070,20): 
 p=(x-x0)*3;d.line((p,0,p,im.height),fill=(255,255,255),width=1);d.text((p,1),str(x),fill='red',stroke_width=1,stroke_fill='white')
for z in range(-12010,-11570,20):
 p=(z-z0)*3;d.line((0,p,im.width,p),fill=(255,255,255),width=1);d.text((0,p),str(z),fill='red',stroke_width=1,stroke_fill='white')
im.save('market_top.png')
