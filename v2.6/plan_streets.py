"""Find suitable signal crossings and bus-stop positions on the existing city surfaces.
No original municipal stop/traffic-light location is inferred."""
from pathlib import Path
import math,json,sys,collections
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
R=json.loads((P.parent/'v25/routes.json').read_text())
MAPS=P.parent/'v25/maps'
sys.path.insert(0,str(P.parent/'v24'));from nbt import *
W=World(P.parent/'v24/package/saves/Aracaju Ultimate')
A={p.stem:dict(np.load(p)) for p in MAPS.glob('*.npz')}
traj={r['id']:np.array([[f['x'],f['z']] for f in r['frames']]) for r in R if r['kind']!='boat'}
trees={k:cKDTree(v) for k,v in traj.items()}
alltra=cKDTree(np.concatenate(list(traj.values())))
signals=[];stops=[];reserved=[]
def at(a,x,z):
 i=int(math.floor(x))-int(a['x0']);j=int(math.floor(z))-int(a['z0'])
 if not (0<=i<a['g'].shape[1] and 0<=j<a['g'].shape[0]):return 0,-2033
 return int(a['g'][j,i]),int(a['h'][j,i])
def nearby_route_dist(x,z):return float(alltra.query([x,z])[0])
def clear_disk(a,x,z,ground,r,allowed,check_raw=False):
 for dx in np.linspace(-r,r,max(3,int(r*4)+1)):
  for dz in np.linspace(-r,r,max(3,int(r*4)+1)):
   if dx*dx+dz*dz>r*r+0.01:continue
   g,h=at(a,x+dx,z+dz)
   if g not in allowed or h!=ground:return False
   if check_raw:
    X,Z=math.floor(x+dx),math.floor(z+dz)
    if any(W.get(X,y,Z) not in AIR for y in range(ground+1,ground+4)):return False
 return True
def rect(a,p,u,v,L,D,H,allowed,raw=False):
 for l in np.linspace(-L/2,L/2,max(3,int(L*2)+1)):
  for d in np.linspace(-D/2,D/2,max(3,int(D*2)+1)):
   x,z=p+u*l+v*d;g,h=at(a,x,z)
   if g not in allowed or h!=H:return False
   if raw and any(W.get(math.floor(x),y,math.floor(z)) not in AIR for y in range(H+1,H+4)):return False
 return True
def basis(fr):
 t=math.radians(fr['yaw']);u=np.array([-math.sin(t),math.cos(t)]);v=np.array([u[1],-u[0]])
 return u,v
def angular(a,b):return abs((a-b+180)%360-180)
def raw_side(a,p,ground,r=.4):
 # permit pavement, and flat open grass only, never walls/roofs/roads
 x,z=p;g,h=at(a,x,z)
 if g not in (2,4) or h!=ground:return False
 for dx,dz in ((0,0),(-r,-r),(-r,r),(r,-r),(r,r)):
  X,Z=math.floor(x+dx),math.floor(z+dz);g,h=at(a,X+.5,Z+.5)
  if h!=ground or g not in (2,4):return False
  b=W.get(X,ground,Z)
  if b not in {'grass_block','sand','smooth_stone','light_gray_concrete','light_gray_concrete_powder','white_concrete','stone','stone_bricks','polished_andesite','andesite','dirt','coarse_dirt','gravel','cobblestone','smooth_sandstone','sandstone','yellow_concrete','white_concrete_powder','yellow_concrete_powder'}:return False
  if any(W.get(X,y,Z) not in AIR for y in range(ground+1,ground+5)):return False
 return nearby_route_dist(x,z)>=3.4
def route_straight(r,j,k=5):
 N=len(r['frames']);p=r['frames'][j]
 return all(angular(p['yaw'],r['frames'][(j+i)%N]['yaw'])<13 and abs(p['y']-r['frames'][(j+i)%N]['y'])<0.1 for i in range(-k,k+1))
def free_reserved(p,d=4):
 return all(np.linalg.norm(np.array(p)-np.array(q))>=d for q in reserved)
def stop_line(r,j,dist):
 # Find a frame dist m upstream of crossing, while keeping continuous approach.
 N=len(r['frames']);f=r['frames'];p=np.array([f[j]['x'],f[j]['z']]);total=0
 for n in range(1,min(45,N//2)):
  i=(j-n)%N;i2=(i+1)%N
  delta=math.hypot(f[i2]['x']-f[i]['x'],f[i2]['z']-f[i]['z']);total+=delta
  if angular(f[j]['yaw'],f[i]['yaw'])>22 or abs(f[j]['y']-f[i]['y'])>.10:return None
  if total>=dist:
   return (i+1)%N,i,total
 return None
def crossing(r):
 if r['kind'] not in ('car','bus'):return None
 a=A[r['area']];f=r['frames'];N=len(f);best=[]
 for j in range(0,N,2):
  if not route_straight(r,j,4):continue
  p=np.array([f[j]['x'],f[j]['z']]);H=round(f[j]['y']-1.02);u,v=basis(f[j])
  stop=stop_line(r,j,6 if r['kind']=='bus' else 4.3)
  if not stop:continue
  # Crosswalk is a 2.5m strip across road. Find the first sidewalk on each side.
  edges=[]
  for s in (-1,1):
   edge=None
   for d in np.arange(2.5,9.6,.5):
    q=p+s*d*v;g,h=at(a,*q)
    if h!=H:break
    if g==2 and clear_disk(a,*q,H,.50,{2,4}) and nearby_route_dist(*q)>3.3:
     edge=float(d);break
    if g not in (1,2):break
   if edge is None:break
   edges.append(edge)
  if len(edges)!=2 or sum(edges)>15.5:continue
  left,right=edges
  # Never lay zebra markings across another road circuit.
  ends=[p-left*v,p+right*v]
  if not all(raw_side(a,q,H,.42) for q in ends):continue
  if any(not rect(a,p+v*d,u,v,2.4,.15,H,{1,2}) for d in np.linspace(-left+.5,right-.5,15)):continue
  seg=np.array([p+v*d for d in np.linspace(-left,right,20)])
  if any(float(t.query(seg)[0].min())<3.1 for rid,t in trees.items() if rid!=r['id']):continue
  # Do not let a crossing touch a second part of the same small loop.
  near=trees[r['id']].query_ball_point(seg,3.3)
  if any(min((i-j)%N,(j-i)%N)>max(15,int(12/(.82 if r['kind']=='bus' else 1.05))) for inds in near for i in inds):continue
  # Signal pole placed toward far curb, 2m beyond stripe, and away from other props.
  pole=None
  for s,d in ((1,right),(-1,left)):
   for lateral in (0.25,.75,1.25):
    for along in (2.,3.,1.7,-2.0):
     q=p+s*(d+lateral)*v+along*u
     if raw_side(a,q,H,.36) and free_reserved(q,5):
      pole=q;break
    if pole is not None:break
   if pole is not None:break
  if pole is None:continue
  if not all(free_reserved(q,4) for q in ends):continue
  score=math.hypot(p[0]-float(a['cx']),p[1]-float(a['cz']))+sum(edges)*1.5
  best.append((score,j,p,u,v,H,left,right,stop,pole))
 if not best:return None
 score,j,p,u,v,H,left,right,stop,pole=min(best,key=lambda t:t[0])
 gate,atidx,d=stop;sid='s'+str(len(signals))
 reserved.extend([pole.tolist(),(p-left*v).tolist(),(p+right*v).tolist()])
 return {'id':sid,'route':r['id'],'area':r['area'],'kind':r['kind'],'frame':j,'gate':gate,'hold_frame':atidx,'hold_distance':round(d,2),'x':round(float(p[0]),3),'y':H+1.015,'z':round(float(p[1]),3),'yaw':f[j]['yaw'],'u':u.tolist(),'v':v.tolist(),'left':left,'right':right,'pole':{'x':round(float(pole[0]),3),'y':H+1.02,'z':round(float(pole[1]),3)},'walk_start':(p-left*v).tolist(),'walk_end':(p+right*v).tolist(),'width_m':round(left+right,1)}
def busstop(r):
 if r['kind']!='bus':return None
 a=A[r['area']];f=r['frames'];N=len(f);options=[]
 for j in range(0,N,2):
  if not route_straight(r,j,4):continue
  p=np.array([f[j]['x'],f[j]['z']]);H=round(f[j]['y']-1.02);u,v=basis(f[j])
  if any(s['route']==r['id'] and min((s['frame']-j)%N,(j-s['frame'])%N)<18 for s in signals):continue
  for side in (-1,1):
   for d in (3.7,4.2,4.7,5.2,5.7,6.2):
    q=p+side*d*v
    if not free_reserved(q,4) or nearby_route_dist(*q)<3.5:continue
    # Shelters need 3x1.4m of actual flat open roadside ground.
    valid=all(raw_side(a,q+u*l+v*w,H,.18) for l in (-1.5,-.75,0,.75,1.5) for w in (-.7,0,.7))
    if valid:
     # Facing the road; front is local -Z.
     direction=-side*v;yaw=math.degrees(math.atan2(-direction[0],direction[1]))
     score=math.hypot(p[0]-float(a['cx']),p[1]-float(a['cz']))+d*2+(0 if side==1 else 2)
     options.append((score,j,q,H,yaw,p,d,'shelter'));break
   else:
    # Compact bus-stop pole when there is not enough pavement for a shelter.
    for d in (3.6,4.1,4.6,5.1,5.6):
     q=p+side*d*v
     if raw_side(a,q,H,.48) and free_reserved(q,4):
      direction=-side*v;yaw=math.degrees(math.atan2(-direction[0],direction[1]))
      score=math.hypot(p[0]-float(a['cx']),p[1]-float(a['cz']))+d*2+30
      options.append((score,j,q,H,yaw,p,d,'pole'));break
 if not options:return None
 score,j,q,H,yaw,p,d,t=min(options,key=lambda o:o[0]);reserved.append(q.tolist())
 return {'id':'b'+str(len(stops)),'route':r['id'],'area':r['area'],'hold_frame':j,'gate':(j+1)%N,'x':round(float(q[0]),3),'y':H+1.02,'z':round(float(q[1]),3),'yaw':round(yaw,2),'bus_position':p.tolist(),'distance_to_bus':round(d,2),'type':t}
# prioritize recognisable locations, use actual terrain so impossible sites skipped
for r in R:
 s=crossing(r)
 if s:signals.append(s);print('SIGNAL',s['route'],s['width_m'],s['hold_distance'],flush=True)
for r in R:
 b=busstop(r)
 if b:stops.append(b);print('BUS STOP',b['route'],b['type'],b['distance_to_bus'],flush=True)
print('totals',len(signals),len(stops),'cache',len(W.chunks),flush=True)
(P/'street_plan.json').write_text(json.dumps({'signals':signals,'stops':stops},indent=2))
