from patios import *
def garage(k,r,data,keep,world=None):
 x0,x1,z0,z1,y0,y1=r['bounds'];v=data['v'];n=list(map(str,data['names']));lock=data['lock']
 a=Tile(k,{'origin':[y0,z0,x0]},dict(v=v,names=n,owner=~lock,road=lock,lock=lock,public=lock,traffic=lock,walk=lock),[])
 a.records=[];a.stats=collections.Counter()
 t=a.top-y0
 features=np.array([b.endswith('_door') or 'glass' in b for b in n])[v].any(axis=0)
 door=np.array([b.endswith('_door') for b in n])[v].any(axis=0)
 surface=PAVING|{'gray_concrete','light_gray_concrete','black_concrete','gray_concrete_powder','light_gray_concrete_powder','stone_bricks','white_concrete'}
 for line in (r['line'],r['line'][::-1]):
  start=np.array(line[0]);end=np.array(line[1]);length=np.linalg.norm(end-start)
  if length<6:continue
  vx,vz=(end-start)/length
  if min(abs(vx),abs(vz))>.25:continue
  dx,dz=int(round(vx)),int(round(vz))
  u,w=int(np.floor(start[0]))-x0,int(np.floor(start[1]))-z0
  if not features[max(w-10,0):w+11,max(u-10,0):u+11].any():continue
  a.stats['near_building']+=1
  for offset in range(1,6):
   if offset+5>length:continue
   mid=start+(offset+2)*(end-start)/length
   U,W=int(np.floor(mid[0]))-x0,int(np.floor(mid[1]))-z0
   def p(j,s):return U+dx*(s-2)-dz*j,W+dz*(s-2)+dx*j
   def near_line(pt):
    X,Z=pt;q=np.array([X+x0+.5,Z+z0+.5])
    return min(np.linalg.norm(q-(a+np.clip(np.dot(q-a,b-a)/np.dot(b-a,b-a),0,1)*(b-a))) for a,b in zip(np.array(line[:-1]),np.array(line[1:])) if np.any(a!=b))
   if any(near_line(p(j,s))<1.38 for j in (-2,2) for s in (0,4)):continue
   if any(near_line(p(0,s))>.85 for s in range(5)):continue
   def top(pt):
    X,Z=pt;return int(t[Z,X])
   def ground(pt):
    X,Z=pt;return n[v[top(pt),Z,X]]
   core=[p(j,s) for j in (-1,0,1) for s in range(6)]
   zone=[p(j,s) for j in range(-2,3) for s in range(5)]
   if any(min(X,Z,79-X,79-Z)<3 or lock[Z,X] for X,Z in zone+core):continue
   a.stats['outside_routes']+=1
   g=top(p(0,0))
   if g<1 or g>len(v)-7 or not all(top(pt)==g for pt in zone+core):continue
   if not all(ground(pt) in surface for pt in core):continue
   a.stats['paved']+=1
   if not all(ground(pt) in surface|{'dirt','grass_block','coarse_dirt'} for pt in zone):continue
   if any(door[Z-2:Z+3,X-2:X+3].any() for X,Z in zone):continue
   if any((X+x0,g+h+y0,Z+z0) in keep or (world and world.get(X+x0,g+h+y0,Z+z0)!='air') for X,Z in zone for h in range(1,5)):continue
   for X,Z in zone:
    edge=(X,Z) in [p(j,s) for j in (-2,2) for s in range(5)]
    a.plan[X+x0,g+4+y0,Z+z0]=('brick_slab' if edge else 'smooth_quartz_slab',dict(type='bottom',waterlogged='false'))
   for j in (-2,2):
    for s in (0,4):
     X,Z=p(j,s)
     for h in (1,2,3):a.plan[X+x0,g+h+y0,Z+z0]=('polished_andesite',{})
   X,Z=p(0,4)
   a.records.append(dict(kind='carport',at=(X+x0,g+y0+1,Z+z0),positions=list(a.plan),normal=[dx,dz],lane=[(X+x0,g+y0+1,Z+z0) for X,Z in core]))
   return a
 return a
if __name__=='__main__':
 root=Path(sys.argv[1]);stats=collections.Counter()
 for k,r in json.loads((root/'drives.json').read_text()).items():
  with np.load(root/(k+'.npz')) as d:a=garage(k,r,d,set())
  stats.update(a.stats)
  if a.records:print(k,a.records[0]['at'])
 print(stats)
