"""Generate safe pavement promenades from the saved terrain, plus verified market aisle routes."""
from pathlib import Path
import math,json,sys,collections
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v24'));from nbt import *
W=World(P.parent/'v24/package/saves/Aracaju Ultimate')
A={p.stem:dict(np.load(p)) for p in (P.parent/'v25/maps').glob('*.npz')}
R=json.loads((P.parent/'v25/routes.json').read_text());S=json.loads((P/'street_plan.json').read_text())
veh=cKDTree(np.concatenate([np.array([[f['x'],f['z']] for f in r['frames']]) for r in R if r['kind']!='boat']))
reserved=[[s['pole']['x'],s['pole']['z']] for s in S['signals']]+[[s['x'],s['z']] for s in S['stops']]
for s in S['signals']:
 reserved+=np.linspace(s['walk_start'],s['walk_end'],10).tolist()
selected=[]
def check(p,H,inside=False):
 x,z=p
 for dx,dz in ((0,0),(-.28,-.28),(-.28,.28),(.28,-.28),(.28,.28)):
  X,Z=math.floor(x+dx),math.floor(z+dz)
  try:
   if W.get(X,H,Z) in AIR|{'water','lava'} or any(W.get(X,y,Z) not in AIR for y in (H+1,H+2,H+3)):return False
   if not inside and W.get(X,H,Z) not in {'smooth_stone','light_gray_concrete','light_gray_concrete_powder','white_concrete','white_concrete_powder','stone','stone_bricks','polished_andesite','andesite','grass_block','sand','dirt','coarse_dirt','gravel','cobblestone','sandstone','yellow_concrete','yellow_concrete_powder','cracked_stone_bricks'}:return False
  except ValueError:return False
 return True
def resample(path,H,area,id):
 # Smooth zigzag: only use interpolation after every quarter-metre sample passes exact block test.
 p=np.array(path,dtype=float);p=np.vstack([p[0],p,p[-1]])
 for sig in (.7,.35,0):
  if sig:s=ndi.gaussian_filter1d(p,sig,axis=0,mode='nearest')
  else:s=p
  d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]
  keep=np.r_[True,np.diff(d)>1e-8];s=s[keep];d=d[keep]
  if len(s)<2 or d[-1]<12:return None
  fine=np.linspace(0,d[-1],max(3,int(d[-1]/.18)+1))
  pts=np.column_stack([np.interp(fine,d,s[:,i]) for i in range(2)])
  if not all(check(q,H,inside=(area=='mercado_interior')) for q in pts):continue
  if area!='mercado_interior' and np.min(veh.query(pts)[0])<4.2:continue
  # Walk at 1.25m/s. Round at ends via stationary turn and reverse instead of jumping.
  dist=np.linspace(0,d[-1],max(2,math.ceil(d[-1]/.25)+1))
  q=np.column_stack([np.interp(dist,d,s[:,i]) for i in range(2)])
  def frame(k):
   t=q[min(k+1,len(q)-1)]-q[max(k-1,0)];yaw=math.degrees(math.atan2(-t[0],t[1]))
   return {'x':round(float(q[k,0]),3),'y':round(H+1.02,3),'z':round(float(q[k,1]),3),'yaw':round(yaw,2)}
  fs=[frame(i) for i in range(len(q))]
  reverse=[dict(x=f['x'],y=f['y'],z=f['z'],yaw=round((f['yaw']+360)%360-180,2)) for f in fs[::-1]]
  # Hold 0.8 seconds and smoothly turn over 4 updates at endpoints
  def turn(f):
   return [dict(f,yaw=round((f['yaw']+a+180)%360-180,2)) for a in (45,90,135,180)]
  frames=fs+turn(fs[-1])+reverse+turn(reverse[-1])
  return {'id':id,'area':area,'length_m':round(2*d[-1],1),'validation_samples':len(pts),'frames':frames,'walkers':(2 if d[-1]>=22 else 1)}
 return None
def promenade(key):
 a=A[key];g,h=a['g'],a['h'];x0,z0=int(a['x0']),int(a['z0']);cx,cz=int(a['cx']),int(a['cz'])
 zz,xx=np.indices(g.shape);X=xx+x0+.5;Z=zz+z0+.5
 # actual mapped sidewalk cells far from vehicle trajectories, not asphalt
 m=(g==2)&(veh.query(np.column_stack([X.ravel(),Z.ravel()]))[0].reshape(g.shape)>4.4)
 if reserved:
  m&=cKDTree(np.array(reserved)).query(np.column_stack([X.ravel(),Z.ravel()]))[0].reshape(g.shape)>2.0
 # connect only at uniform height, select nearest usable component
 found=0
 for H in sorted(np.unique(h[m]),key=lambda y:-int(np.sum(m&(h==y))))[:7]:
  mask=m&(h==H);lab,n=ndi.label(mask);counts=np.bincount(lab.ravel());counts[0]=0
  good=counts[lab]>=24
  if not good.any():continue
  order=np.argsort(np.where(good,(X-cx)**2+(Z-cz)**2,1e15),axis=None)
  tried=set()
  for k in order[:10000]:
   z,x=np.unravel_index(k,g.shape)
   if not good[z,x]:break
   if (X[z,x]-cx)**2+(Z[z,x]-cz)**2>175**2:break
   l=lab[z,x]
   if l in tried:continue
   tried.add(l);q=collections.deque([(z,x)]);parent={(z,x):None};depth={(z,x):0};target=[]
   while q:
    p=q.popleft();d=depth[p]
    if 15<=d<=36 and math.hypot(p[0]-z,p[1]-x)>12:target.append((d,p))
    if d>=36:continue
    for dz,dx in ((1,0),(-1,0),(0,1),(0,-1)):
     rz,rx=p[0]+dz,p[1]+dx;v=(rz,rx)
     if 0<=rz<g.shape[0] and 0<=rx<g.shape[1] and lab[rz,rx]==l and v not in parent:
      parent[v]=p;depth[v]=d+1;q.append(v)
   for d,t in sorted(target,key=lambda v:-v[0])[::max(1,len(target)//10)]:
    path=[];cur=t
    while cur is not None:
     path.append((cur[1]+x0+.5,cur[0]+z0+.5));cur=parent[cur]
    path=path[::-1];p=path[0]
    walk=resample(path,int(H),key,'p'+str(len(selected)))
    if walk:
     selected.append(walk);reserved.extend(path[::4]);print('WALK',key,walk['length_m'],walk['walkers'],flush=True);found+=1;break
   if found>=1:return
for key in ('caranguejo','arcos','pitu','oceanario','icone','aruana','mercado','centro','mirante','farol','sementeira','por_do_sol','aeroporto','santo'):
 promenade(key)
# Two flat public avenues through the actual Antônio Franco courtyard, selected
# on the known central axis. No assumptions about private rooms.
for direction in (0,1):
 path=[]
 for i in range(-20,21):
  x=5967.5+(i if direction==0 else 0);z=-11631.5+(0 if direction==0 else i)
  path.append((x,z))
 runs=[];cur=[]
 for p in path:
  if check(p,-1577,True):cur.append(p)
  else:
   if cur:runs.append(cur);cur=[]
 if cur:runs.append(cur)
 for run in sorted(runs,key=len,reverse=True):
  if len(run)<13:continue
  w=resample(run,-1577,'mercado_interior','p'+str(len(selected)))
  if w:selected.append(w);print('MARKET WALK',w['length_m'],w['walkers'],flush=True);break
print('TOTAL',len(selected),'paths',sum(x['walkers'] for x in selected),'walkers',flush=True)
(P/'walk_plan.json').write_text(json.dumps(selected,separators=(',',':')))
