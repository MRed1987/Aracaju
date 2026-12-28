from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v24'))
from nbt import *
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
BASE=Path(__file__).resolve().parents[1]/'v24/package/saves/Aracaju Ultimate'
OUT=Path(__file__).resolve().parent/'maps';OUT.mkdir(exist_ok=True)
AREAS={'caranguejo':(5741,-2232),'arcos':(6034,-2571),'pitu':(6481,-3365),'oceanario':(6824,-3676),'icone':(4335,-8010),'aruana':(2865,1665),'mercado':(5967,-11632),'centro':(5655,-10975),'mirante':(6094,-8848),'farol':(5252,-4609),'sementeira':(5372,-7298),'por_do_sol':(-5132,9892),'ilha':(-6460,15130),'aeroporto':(3394,-2805),'santo':(4836,-12808)}
ROAD={'gray_concrete','gray_terracotta','cyan_terracotta','gray_concrete_powder'}
OTHER={'smooth_stone','light_gray_concrete_powder','light_gray_concrete','white_concrete','white_concrete_powder','yellow_concrete','yellow_concrete_powder'}
def extract(key,cx,cz,half=256):
 x0=(cx-half)//16*16;z0=(cz-half)//16*16;size=half*2
 grid=np.zeros((size,size),dtype=np.uint8);h=np.full((size,size),-2033,dtype=np.int16)
 w=World(BASE)
 for z in range(z0,z0+size,16):
  for x in range(x0,x0+size,16):
   try:c=w.chunk(x//16,z//16)
   except ValueError:continue
   w.chunks.clear()
   hm=get(get(c.d,'Heightmaps',{}),'WORLD_SURFACE')
   if not hm:continue
   ys=unpack_longs(hm,12,256).reshape(16,16)-2033
   g=np.zeros((16,16),np.uint8)
   for j in range(16):
    for i in range(16):
     y=int(ys[j,i]);b=c.get(i,y,j)
     if b=='water':g[j,i]=3
     elif -1610<y<-1500 and b in ROAD|OTHER and c.get(i,y-1,j)=='stone' and c.get(i,y-2,j)=='stone':
      g[j,i]=1 if b in ROAD else 2
     elif -1610<y<-1500 and b in ROAD:g[j,i]=5
     elif -1610<y<-1500 and b in (OTHER|{'polished_andesite','andesite','stone_bricks','stone','cracked_stone_bricks'}):g[j,i]=6
     elif b in AIR:g[j,i]=0
     else:g[j,i]=4
   grid[z-z0:z-z0+16,x-x0:x-x0+16]=g;h[z-z0:z-z0+16,x-x0:x-x0+16]=ys
 dist,idx=ndi.distance_transform_edt(grid!=1,return_indices=True)
 close=abs(h-h[idx[0],idx[1]])<=1
 grid[(grid==5)&(dist<=4)&close]=1
 grid[(grid==6)&(dist<=2)&close]=2
 grid[grid>=5]=4
 np.savez_compressed(OUT/f'{key}.npz',g=grid,h=h,x0=x0,z0=z0,cx=cx,cz=cz)
 colors=np.array([[26,28,32],[220,220,220],[133,133,133],[24,89,150],[53,63,51]],np.uint8)
 im=Image.fromarray(colors[grid]);d=ImageDraw.Draw(im);d.ellipse((cx-x0-4,cz-z0-4,cx-x0+4,cz-z0+4),outline='red',width=2);im.save(OUT/f'{key}.png')
 road=grid==1
 print(key,'road',road.sum(),'width >= 2.5m',int((ndi.distance_transform_edt(road)>=2).sum()),'water',int((grid==3).sum()),flush=True)
if __name__=='__main__':
 for key,(x,z) in AREAS.items():
  if not (OUT/f'{key}.npz').exists():extract(key,x,z)
