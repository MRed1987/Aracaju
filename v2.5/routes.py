"""Generate and validate closed routes from the actual Anvil world road surface."""
from pathlib import Path
import numpy as np, math, json, heapq
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
from extract import OUT,AREAS
P=Path(__file__).parent
# dimensions, metres per four game ticks
K={'car':(1.90,3.8,1.05),'bus':(2.40,6.84,0.82),'cart':(1.65,4.60,0.39),'boat':(2.5,5.60,0.65)}
PREFER={'caranguejo':['bus','car'],'arcos':['car','cart'],'pitu':['bus','car'],'oceanario':['car','bus'],'icone':['bus','car'],'aruana':['car','cart'],'mercado':['cart','bus','car'],'centro':['car','bus'],'mirante':['bus','car'],'farol':['car','bus'],'sementeira':['car'],'por_do_sol':['boat','cart'],'ilha':['boat'],'aeroporto':['bus','car'],'santo':['car','bus']}
STEPS=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(-1,-1,1.414),(1,-1,1.414),(-1,1,1.414)]
def astar(mask,cost,a,b):
 ny,nx=mask.shape;ax,az=a;bx,bz=b
 start=az*nx+ax;end=bz*nx+bx
 q=[(math.hypot(ax-bx,az-bz),0,start)];prev={};dist={start:0}
 while q:
  _,d,p=heapq.heappop(q)
  if p==end:
   r=[(bx,bz)]
   while p!=start:p=prev[p];r.append((p%nx,p//nx))
   return r[::-1]
  if d>dist[p]+1e-8:continue
  x,z=p%nx,p//nx
  for dx,dz,k in STEPS:
   i,j=x+dx,z+dz
   if i<0 or j<0 or i>=nx or j>=ny or not mask[j,i]:continue
   if dx and dz and not(mask[z,i] and mask[j,x]):continue
   n=j*nx+i;v=d+k*float(cost[j,i])
   if v<dist.get(n,1e30):
    dist[n]=v;prev[n]=p;heapq.heappush(q,(v+math.hypot(i-bx,j-bz),v,n))
 return None
def sample(points,step):
 p=np.asarray(points,float);p=np.vstack([p,p[0]])
 d=np.linalg.norm(np.diff(p,axis=0),axis=1);keep=np.r_[True,d>1e-6];p=p[keep]
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 n=max(1,int(round(dist[-1]/step)));s=np.linspace(0,dist[-1],n,endpoint=False)
 return np.column_stack([np.interp(s,dist,p[:,i]) for i in range(2)]),dist[-1]
def validate(points,kind,road,h):
 w,length,speed=K[kind]
 # Recheck at 0.25 m, with oriented swept footprint, at intermediate turning orientations.
 q,l=sample(points,.25)
 delta=np.roll(q,-2,axis=0)-np.roll(q,2,axis=0);norm=np.linalg.norm(delta,axis=1)
 if norm.min()<.05:return None
 u=delta/norm[:,None];v=np.column_stack([-u[:,1],u[:,0]])
 floor=np.full(len(q),-9999.);low=np.full(len(q),9999.)
 H,W=road.shape
 for along in np.linspace(-length/2,length/2,int(length/.45)+2):
  for side in np.linspace(-w/2,w/2,int(w/.4)+2):
   r=q+u*along+v*side
   x=np.floor(r[:,0]+.5).astype(int);z=np.floor(r[:,1]+.5).astype(int)
   if (x.min()<0 or z.min()<0 or x.max()>=W or z.max()>=H or not np.all(road[z,x])):return None
   floor=np.maximum(floor,h[z,x]);low=np.minimum(low,h[z,x])
 if np.max(floor-low)>2:return None
 # Smooth frames using arc length. Heights at swept samples safely above block tops.
 frame,l=sample(points,speed)
 # Use nearest dense sample with max height in nearby interval to avoid clipping on steps.
 from scipy.spatial import cKDTree
 ds,ind=cKDTree(q).query(frame)
 y=ndi.maximum_filter1d(floor,size=5,mode='wrap')[ind]+1.02
 if kind=='boat':y-=.16
 d=np.roll(frame,-1,axis=0)-np.roll(frame,1,axis=0)
 yaw=np.rad2deg(np.arctan2(-d[:,0],d[:,1]))
 # Reject tight snapping/cusps and preserve continuous angle interpolation along each segment.
 change=(np.roll(yaw,-1)-yaw+180)%360-180
 if np.max(np.abs(change))>38:return None
 if np.max(abs(np.roll(y,-1)-y))>1.01:return None
 return frame,y,yaw,l,len(q)
def route_candidates(g,h,cx,cz,kind,used):
 road=g==1
 # Adjacent mapped stone-foundation pavement/markings only, within 1.42m of asphalt.
 safe=road|((g==2)&(ndi.distance_transform_edt(~road)<=1.42))
 # Guarantee footprint remains on actual mapped paved surfaces.
 dist=ndi.distance_transform_edt(safe)
 # Holes identify city blocks. Small gaps in asphalt are bridged only for island discovery.
 closure=ndi.binary_closing(safe,iterations=2)
 holes=ndi.binary_fill_holes(closure)&~closure
 labs,n=ndi.label(holes);objects=ndi.find_objects(labs)
 cand=[]
 for i,slc in enumerate(objects,1):
  if not slc:continue
  z,x=slc;hh,ww=z.stop-z.start,x.stop-x.start
  if min(hh,ww)<12 or max(hh,ww)>175:continue
  yy,xx=np.nonzero(labs[slc]==i);size=len(yy)
  if size<170 or size>18000:continue
  px, pz=x.start+xx.mean(),z.start+yy.mean();distance=math.hypot(px-cx,pz-cz)
  if any(math.hypot(px-a,pz-b)<25 for a,b in used):continue
  cand.append((distance-(min(size,4000)**.5)*.25,i,px,pz,slc))
 for _,i,px,pz,slc in sorted(cand)[:27]:
  zh,xh=slc
  # Local circle of road around the city block. Stay within 25m of its boundary.
  z0=max(0,zh.start-23);z1=min(g.shape[0],zh.stop+23);x0=max(0,xh.start-23);x1=min(g.shape[1],xh.stop+23)
  hole=(labs[z0:z1,x0:x1]==i);dh=ndi.distance_transform_edt(~hole)
  localdist=dist[z0:z1,x0:x1];hh,ww=hole.shape
  zz,xx=np.indices(hole.shape);ang=np.arctan2(zz-(pz-z0),xx-(px-x0));radius=np.hypot(zz-(pz-z0),xx-(px-x0))
  for clear in (2.0,1.5,1.0):
   allowed=(localdist>=clear)&(dh<=22)&(dh>=1)
   # prefer center of road and not outer parallel streets
   cost=1+1.7/(np.maximum(localdist,.5))+.026*dh
   nodes=[]
   for a in np.linspace(0,2*np.pi,8,endpoint=False):
    dif=np.abs((ang-a+np.pi)%(2*np.pi)-np.pi)
    score=np.where(allowed, dif*35+dh*.42+2.6/np.maximum(localdist,.5),1e9)
    j,k=np.unravel_index(score.argmin(),score.shape)
    if score[j,k]>=1e8:break
    nodes.append((int(k),int(j)))
   if len(nodes)!=8 or len(set(nodes))!=8:continue
   points=[]
   for a,b in zip(nodes,nodes[1:]+nodes[:1]):
    sub=astar(allowed,cost,a,b)
    if sub is None:break
    points+=sub[:-1]
   else:
    if len(points)<55 or len(points)!=len(set(points)):continue
    pt=np.array(points,float)+[x0,z0]
    # Smooth right-angle turns, then inspect complete swept footprints.
    for sig in (2.5,1.7,1.,.6):
     pp=ndi.gaussian_filter1d(pt,sig,axis=0,mode='wrap')
     value=validate(pp,kind,safe,h)
     if value and 65<value[3]<680:
      return value,(px,pz),pp,safe
 return None
def capsule_route(g,h,cx,cz,kind,used):
 road=g==1;safe=road|((g==2)&(ndi.distance_transform_edt(~road)<=1.42))
 dist=ndi.distance_transform_edt(safe)
 # Search for a paved turning circuit only where there is room for the entire vehicle.
 zz,xx=np.indices(g.shape)
 near=np.where((dist>=3.3)&((xx-cx)**2+(zz-cz)**2<190**2))
 order=np.argsort((near[1]-cx)**2+(near[0]-cz)**2)
 for j in order[::9][:800]:
  x,z=near[1][j],near[0][j]
  if any(math.hypot(x-a,z-b)<25 for a,b in used):continue
  for a in (34,23,14,9,5):
   for r in (3.4,2.7,4.2):
    if kind=='bus' and r<3.4:continue
    for theta in np.linspace(0,np.pi,24,endpoint=False):
     u=np.array([np.cos(theta),np.sin(theta)]);v=np.array([-u[1],u[0]])
     t=np.linspace(-np.pi/2,np.pi/2,36);t2=t+np.pi
     pts=np.concatenate([np.array([x,z])+u*a+r*(np.cos(t)[:,None]*u+np.sin(t)[:,None]*v),np.array([x,z])-u*a+r*(np.cos(t2)[:,None]*u+np.sin(t2)[:,None]*v)])
     q,_=sample(pts,1.0);ix=np.round(q[:,0]).astype(int);iz=np.round(q[:,1]).astype(int)
     if ix.min()<0 or iz.min()<0 or ix.max()>=g.shape[1] or iz.max()>=g.shape[0] or np.min(dist[iz,ix])<1.6:continue
     value=validate(pts,kind,safe,h)
     if value and value[3]>=36:return value,(x,z),pts,safe
 return None
def boat_route(g,h,cx,cz):
 road=g==3;dist=ndi.distance_transform_edt(road)
 zz,xx=np.indices(g.shape)
 # A loop near the shore; keep 6m from all non-water blocks.
 candidates=np.where(dist>=10)
 order=np.argsort((candidates[1]-cx)**2+(candidates[0]-cz)**2)
 for j in order[::15][:3000]:
  x,z=candidates[1][j],candidates[0][j]
  for a,b in [(32,15),(24,12),(18,9),(12,8)]:
   for direction in (0,np.pi/4,np.pi/2,3*np.pi/4):
    t=np.linspace(0,2*np.pi,200,endpoint=False);a1=a*np.cos(t);b1=b*np.sin(t)
    pp=np.column_stack([x+a1*np.cos(direction)-b1*np.sin(direction),z+a1*np.sin(direction)+b1*np.cos(direction)])
    result=validate(pp,'boat',road,h)
    if result:return result,(x,z),pp,road
 return None
def make():
 result=[];maps=[]
 for key,kinds in PREFER.items():
  a=np.load(OUT/f'{key}.npz');g,h=a['g'],a['h'];x0,z0=int(a['x0']),int(a['z0']);cx,cz=int(a['cx'])-x0,int(a['cz'])-z0
  used=[];im=Image.open(OUT/f'{key}.png').convert('RGB');d=ImageDraw.Draw(im)
  for kind in kinds:
   found=boat_route(g,h,cx,cz) if kind=='boat' else route_candidates(g,h,cx,cz,kind,used)
   if not found and kind!='boat':found=capsule_route(g,h,cx,cz,kind,used)
   if not found:print(key,kind,'NO safe closed route',flush=True);continue
   (frame,y,yaw,length,checks),mid,pp,safe=found;used.append(mid)
   dist=np.min(np.hypot(frame[:,0]-cx,frame[:,1]-cz))
   if dist>195:print(key,kind,'too far',round(dist),flush=True);continue
   # Rotate loop to the nearest point to the named place. Bus/cart dwell at that point.
   i=int(np.argmin(np.hypot(frame[:,0]-cx,frame[:,1]-cz)))
   frame,y,yaw=(np.roll(v,-i,axis=0) for v in (frame,y,yaw))
   # Dwell 3.2 seconds / 16 updates, except boats and cars.
   frames=[{'x':round(float(x+x0+.5),3),'y':round(float(yy),3),'z':round(float(z+z0+.5),3),'yaw':round(float(ya),2)} for (x,z),yy,ya in zip(frame,y,yaw)]
   if kind in ('bus','cart'):frames= [frames[0]]*16+frames
   tag=key+'_'+kind
   result.append({'id':tag,'area':key,'kind':kind,'length_m':round(length,1),'closest_landmark_m':round(float(dist),1),'swept_samples':checks,'dwell_frames':16 if kind in ('bus','cart') else 0,'frames':frames})
   color={'car':'#f4cb42','bus':'#39e4ff','cart':'#ff9673','boat':'#72f28c'}[kind]
   d.line([tuple(p) for p in pp]+[tuple(pp[0])],fill=color,width=3);d.ellipse((frame[0,0]-4,frame[0,1]-4,frame[0,0]+4,frame[0,1]+4),fill=color)
   print(tag,'length',round(length), 'm, frames',len(frames),'closest',round(dist),'swept',checks,flush=True)
  im.thumbnail((400,400));d=ImageDraw.Draw(im);d.rectangle((0,0,400,21),fill='#19232c');d.text((8,5),key.upper(),fill='white');maps.append(im)
 cols=3;rows=math.ceil(len(maps)/cols);sheet=Image.new('RGB',(cols*400,rows*400),'#19232c')
 for i,im in enumerate(maps):sheet.paste(im,((i%cols)*400,(i//cols)*400))
 sheet.save(P/'route_map.png');(P/'routes.json').write_text(json.dumps(result,separators=(',',':')))
 print('TOTAL',len(result),'routes',sum(len(r['frames']) for r in result),'frames',flush=True)
if __name__=='__main__':make()
