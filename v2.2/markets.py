from nbt import *
from scipy.ndimage import label,distance_transform_edt
from scipy.spatial.transform import Rotation
import random,uuid,json
random.seed(724)
W=World('package/saves/Aracaju Ultimate')
A=np.load('top.npz',allow_pickle=True);H=A['heights'];N=A['names'];X0=int(A['x0']);Z0=int(A['z0'])
tag='mercados';counts=collections.Counter();displays=[]
def select_mask(bounds,height):
 x1,x2,z1,z2=bounds
 b=H[z1-Z0:z2-Z0,x1-X0:x2-X0]==height;l,n=label(b);big=1+int(np.argmax(np.bincount(l.ravel())[1:]))
 m=l==big;return {(x1+x,z1+z) for z,x in zip(*np.where(m))}
def block(x,y,z,b,props=None):W.set(int(x),int(y),int(z),b,props)
def fill(x1,x2,y1,y2,z1,z2,b,props=None):
 for x in range(x1,x2+1):
  for z in range(z1,z2+1):
   for y in range(y1,y2+1):block(x,y,z,b,props)
def surf(x,z):return W.top(x,z)[0]
def display(p,size,b,rot=None):
 p=np.array(p,dtype=float);s=np.array(size,dtype=float);R=np.eye(3) if rot is None else rot
 q=Rotation.from_matrix(R).as_quat();t=-R@(s/2)
 ident=uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v22/'+tag+'/'+str(len(displays))+'/'+str(tuple(p)))
 e={'id':T(8,'minecraft:block_display'),'UUID':T(11,ident.bytes),'Pos':T(9,(6,p.tolist())),'Motion':T(9,(6,[0.,0.,0.])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v22',tag])),'Invulnerable':T(1,1),'NoGravity':T(1,1),'block_state':T(10,state(b)),'transformation':T(10,{'translation':T(9,(5,t.tolist())),'scale':T(9,(5,s.tolist())),'left_rotation':T(9,(5,q.tolist())),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'billboard':T(8,'fixed'),'view_range':T(5,1.25),'width':T(5,2.),'height':T(5,2.),'shadow_radius':T(5,0.)}
 W.add_entity(p[0],p[2],e);displays.append({'p':p.tolist(),'s':s.tolist(),'b':b,'R':R.tolist(),'tag':tag});counts[tag]+=1
def beam(a,b,w,mat,depth=None):
 a=np.array(a,float);b=np.array(b,float);v=b-a;length=np.linalg.norm(v)
 if length<.001:return
 y=v/length;helper=np.array([0.,0.,1.]) if abs(y[2])<.95 else np.array([1.,0.,0.])
 x=np.cross(y,helper);x/=np.linalg.norm(x);z=np.cross(x,y);R=np.column_stack([x,y,z])
 display((a+b)/2,(w,length,depth or w),mat,R)
def light(x,y,z,level=13):
 if W.get(x,y,z) in AIR:block(x,y,z,'light',{'level':str(level)})
def text_display(p,txt,scale=.35,yaw=0,color='white',background=0):
 # The JSON text component is the vanilla 1.21.4 text-display format.
 e={'id':T(8,'minecraft:text_display'),'UUID':T(11,uuid.uuid5(uuid.NAMESPACE_URL,'aracaju-v22/text/'+str(p)+txt).bytes),'Pos':T(9,(6,list(map(float,p)))),'Rotation':T(9,(5,[float(yaw),0.])), 'Tags':T(9,(8,['aracaju_v22',tag])),'NoGravity':T(1,1),'Invulnerable':T(1,1),'text':T(8,json.dumps({'text':txt,'color':color,'bold':True},ensure_ascii=False)),'billboard':T(8,'fixed'),'background':T(3,background),'shadow':T(1,0),'see_through':T(1,0),'line_width':T(3,300),'transformation':T(10,{'translation':T(9,(5,[0.,0.,0.])),'scale':T(9,(5,[scale]*3)),'left_rotation':T(9,(5,[0.,0.,0.,1.])),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'view_range':T(5,1.5)}
 W.add_entity(p[0],p[2],e);counts[tag+'_text']+=1
# Oriented local stall coordinates; right vector is x axis, facing front vector z axis.
def booth(x,y,z,facing,typ,index,canopy=True):
 theta=math.radians(facing);R=Rotation.from_euler('y',theta).as_matrix();o=np.array([x,y,z],float)
 def pos(a,b,c):return o+R@np.array([a,b,c])
 def d(a,b,c,s,mat):display(pos(a,b,c),s,mat,R)
 def supports():
  for a in [-1.25,1.25]:
   for c in [-.66,.66]:d(a,.52,c,(.18,1.,.18),'dark_oak_wood')
  d(0,.96,0,(3.0,.22,1.65),'smooth_sandstone' if typ=='craft' else 'spruce_planks')
  d(0,.48,-.7,(2.75,.65,.1),'spruce_planks')
 supports()
 if canopy:
  col=['red_wool','blue_wool','green_wool','yellow_wool','orange_wool'][index%5]
  for a in [-1.4,1.4]:
   for c in [-.72,.72]:d(a,1.9,c,(.11,2.1,.11),'stripped_spruce_wood')
  for i in range(6):d(-1.25+i*.5,2.9,0,(.5,.1,1.9),col if i%2==0 else 'white_wool')
  d(0,2.72,.93,(3,.25,.07),col)
 colors={'fruit':['lime_terracotta','orange_terracotta','yellow_wool','red_terracotta','green_terracotta'],
         'spice':['yellow_terracotta','red_terracotta','orange_terracotta','brown_terracotta','white_terracotta'],
         'fish':['light_blue_terracotta','gray_terracotta','white_concrete','cyan_terracotta','light_gray_concrete'],
         'craft':['brown_terracotta','orange_terracotta','yellow_terracotta','red_terracotta','blue_terracotta'],
         'flowers':['red_wool','magenta_wool','pink_wool','yellow_wool','white_wool']}[typ]
 if typ=='flowers':
  for a in [-1.,0.,1.]:
   d(a,1.23,0,(.62,.45,.62),'blue_terracotta')
   for k in range(3):
    off=(k-1)*.16
    d(a+off,1.64,.0,(.05,.48,.05),'green_terracotta')
    d(a+off,1.87+random.uniform(-.08,.12),random.uniform(-.1,.1),(.26,.22,.26),colors[(index+k)%len(colors)])
 elif typ=='craft':
  # Pottery silhouettes, woven goods and bright folded textiles.
  for a in [-1.08,-.32,.42,1.07]:
   idx=random.randrange(len(colors));m=colors[idx]
   d(a,1.17,0,(.49,.20,.49),m);d(a,1.43,0,(.38,.34,.38),m);d(a,1.64,0,(.28,.13,.28),'terracotta')
  for i,a in enumerate([-1.,-.35,.35,1.]):
   d(a,2.02,-.64,(.45,.75,.13),['red_wool','yellow_wool','blue_wool','white_wool'][(i+index)%4])
 else:
  for i,a in enumerate([-1.0,0.,1.0]):
   mat=colors[(index+i)%len(colors)]
   d(a,1.12,0,(.87,.14,1.36),'stripped_spruce_wood')
   if typ=='fish':
    d(a,1.21,0,(.81,.08,1.24),'white_concrete')
    for k in range(3):
     off=(k-1)*.25;d(a+off,1.31,0,(.17,.17,.75),mat);d(a+off,1.31,.43,(.29,.10,.14),'gray_terracotta')
   elif typ=='spice':
    d(a,1.25,0,(.71,.25,1.12),'brown_terracotta');d(a,1.47,0,(.64,.24,.98),mat);d(a,1.61,0,(.40,.10,.65),mat)
   else:
    # Shallow crates loaded with individually modelled produce.
    d(a,1.24,0,(.87,.24,1.33),'oak_planks')
    for u in [-.23,.23]:
     for v in [-.39,0.,.39]:
      d(a+u,1.46+random.uniform(-.05,.05),v,(.36,.30,.34),mat)
 counts['stalls_'+typ]+=1
# Antônio Franco — preserve old footprint and courtyard, rebuild distinctive clock tower.
tag='antonio_franco'
cx,cz=5967,-11632;g=-1577
# Existing tower location: base clear only its 11x11 public central footprint.
fill(cx-5,cx+5,g+1,-1550,cz-5,cz+5,'air')
for x in range(cx-5,cx+6):
 for z in range(cz-5,cz+6):
  if abs(x-cx)>=4 and abs(z-cz)>=4:
   for y in range(g+1,g+7):block(x,y,z,'smooth_sandstone' if y>g+1 else 'bricks')
# Four arched openings with stepped cornice, lighter sandstone and reddish plinth.
for facing in [0,90,180,270]:
 R=Rotation.from_euler('y',math.radians(facing)).as_matrix()
 def v(u,y,n):return np.array([cx+.5,y,cz+.5])+R@np.array([u,0,n])
 for i in range(16):
  a=math.pi*i/16;b=math.pi*(i+1)/16
  beam(v(3.35*math.cos(a),g+4+3.35*math.sin(a),4.8),v(3.35*math.cos(b),g+4+3.35*math.sin(b),4.8),.64,'smooth_sandstone',.72)
 for u in [-4.3,4.3]:
  display(v(u,g+3,5.05),(.58,4.9,.45),'smooth_sandstone',R)
  display(v(u,g+.75,5.1),(1.2,.9,.55),'bricks',R)
 for u in [-3.9,3.9]:display(v(u,g+5.9,5.05),(1.3,.55,.65),'smooth_sandstone',R)
 # triangular pediment accents
 for u,sig in [(-1,-1),(1,1)]:beam(v(0,g+8.1,4.85),v(sig*4.8,g+6.6,4.85),.34,'light_gray_concrete')
 display(v(0,g+7.05,4.90),(1.1,1.1,.45),'smooth_sandstone',R)
# base, tapered rust shaft and gold clock chamber.
for y in range(g+7,g+10):
 for x in range(cx-4,cx+5):
  for z in range(cz-4,cz+5):block(x,y,z,'smooth_sandstone')
for y in range(g+10,g+24):
 r=max(1,int(round(3.0-(y-(g+10))*.105)))
 for x in range(cx-r,cx+r+1):
  for z in range(cz-r,cz+r+1):block(x,y,z,'orange_terracotta' if abs(x-cx)!=r or abs(z-cz)!=r else 'smooth_sandstone')
# Slim tapered facade ornaments and circular vents on all faces.
for angle in [0,90,180,270]:
 R=Rotation.from_euler('y',math.radians(angle)).as_matrix()
 def v(u,y,n):return np.array([cx+.5,y,cz+.5])+R@np.array([u,0,n])
 for sgn in [-1,1]:
  beam(v(sgn*3.48,g+10,3.53),v(sgn*1.48,g+24,1.53),.14,'white_concrete')
 for by,n in [(g+12,3.53),(g+18,2.53),(g+21,2.53)]:
  if by==g+18:
   for i in range(12):
    a=2*math.pi*i/12;b=2*math.pi*(i+1)/12
    beam(v(.62*math.cos(a),by+.62*math.sin(a),n),v(.62*math.cos(b),by+.62*math.sin(b),n),.19,'smooth_quartz')
   display(v(0,by,n-.04),(.89,.89,.16),'gray_concrete',R)
  else:display(v(0,by,n),(.31,2.1,.17),'white_concrete',R)
fill(cx-2,cx+2,g+24,g+28,cz-2,cz+2,'yellow_terracotta')
fill(cx-2,cx+2,g+28,g+28,cz-2,cz+2,'gray_concrete')
fill(cx-1,cx+1,g+29,g+29,cz-1,cz+1,'light_gray_concrete')
block(cx,g+30,cz,'lightning_rod',{'facing':'up','powered':'false','waterlogged':'false'})
for ang in [0,90,180,270]:
 R=Rotation.from_euler('y',math.radians(ang)).as_matrix()
 def v(u,y,n):return np.array([cx+.5,y,cz+.5])+R@np.array([u,0,n])
 for i in range(24):
  a=2*math.pi*i/24;b=2*math.pi*(i+1)/24
  beam(v(1.59*math.sin(a),g+26.1+1.59*math.cos(a),2.57),v(1.59*math.sin(b),g+26.1+1.59*math.cos(b),2.57),.22,'smooth_quartz')
  # black face wedges via radial beams
  beam(v(0,g+26.1,2.55),v(1.43*math.sin(a),g+26.1+1.43*math.cos(a),2.55),.40,'black_concrete')
  if i%2==0:beam(v(1.2*math.sin(a),g+26.1+1.2*math.cos(a),2.66),v(1.4*math.sin(a),g+26.1+1.4*math.cos(a),2.66),.09,'gold_block')
 beam(v(0,g+26.1,2.73),v(-.67,g+26.93,2.73),.15,'gold_block');beam(v(0,g+26.1,2.75),v(.99,g+26.67,2.75),.11,'gold_block')
# tile the public courtyard, retain roof and existing outer walls.
for x in range(5951,5984):
 for z in range(-11645,-11618):
  if abs(x-cx)<=5 and abs(z-cz)<=5:continue
  if W.top(x,z)[0]<=g+1:block(x,g,z,'smooth_sandstone' if (x+z)%8 else 'polished_granite')
# Add real craft and food stalls inside perimeter under existing roof, carefully within walkable shell.
for i,x in enumerate(range(5946,5990,6)):
 for z,f in [(-11653,0),(-11612,180)]:
  booth(x+.5,g+1,z+.5,f,'craft' if i%3!=0 else 'spice',i,False);light(x,g+5,z)
for i,z in enumerate(range(-11645,-11617,6)):
 for x,f in [(5945,90),(5989,270)]:
  booth(x+.5,g+1,z+.5,f,'craft',i,False);light(x,g+5,z)
# Name plaque and courtyard seating.
for f,z in [(0,-11606.85),(180,-11658.15)]:
 display((5967.5,g+5.9,z),(12,1.4,.15),'smooth_sandstone')
 text_display((5967.5,g+5.54,z+(0.1 if f==0 else -.1)),'MERCADO ANTÔNIO FRANCO',.92,f,'dark_gray')
for x,z in [(5954,-11642),(5980,-11642),(5954,-11623),(5980,-11623)]:
 display((x+.5,g+1.3,z+.5),(2.6,.6,.7),'spruce_planks');display((x+.5,g+1.85,z+.16),(2.6,.6,.16),'spruce_planks')
# Thales Ferraz — use exact connected historic curved footprint from the existing mapped roof.
tag='thales_ferraz';mt=select_mask((5925,6015,-11772,-11697),-1566)
gT=-1579
# Outer/inner edges, and distance to nearest open air. Shape retains curved courtyard.
for x,z in sorted(mt):
 edge=any((x+dx,z+dz) not in mt for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])
 block(x,gT,z,'polished_granite' if (x+z)%7==0 else 'smooth_sandstone')
 for y in range(gT+1,-1565):block(x,y,z,'air')
 if edge:
  # arched porticoes. Alternate piers and openings based on the orientation.
  horizontal=(x,z-1) not in mt or (x,z+1) not in mt;t=x if horizontal else z
  mod=t%7; h=5 if mod in [2,3,4] else 4 if mod in [1,5] else 0
  for y in range(gT+1,gT+7):
   if y-gT>h or h==0:block(x,y,z,'yellow_terracotta' if y>gT+1 else 'bricks')
  for y in range(gT+7,gT+9):block(x,y,z,'smooth_sandstone')
 else:
  block(x,gT+8,z,'spruce_planks')
 # variation in roof panels (old gray roof replaced with pale metal roof)
 block(x,gT+9,z,'light_gray_concrete' if (x//4+z//4)%4 else 'smooth_stone')
 if (x+z)%14==0 and edge:block(x,gT+10,z,'smooth_sandstone')
# Accent the perimeter with contrasting ledge and sheltered vendors across the inside edges.
for x,z in sorted(mt):
 if (x,z-1) not in mt or (x,z+1) not in mt or (x-1,z) not in mt or (x+1,z) not in mt:
  block(x,gT+9,z,'smooth_sandstone')
# Select natural rows inside ring, keep a continuous corridor and central yard.
for i,x in enumerate(range(5937,6001,7)):
 for z in [-11757,-11705]:
  if all((x+dx,z+dz) in mt for dx in [-2,0,2] for dz in [-1,0,1]):
   booth(x+.5,gT+1,z+.5,0 if z==-11757 else 180,'spice' if i%2==0 else 'craft',i,False);light(x,gT+5,z)
for i,z in enumerate(range(-11748,-11710,7)):
 for x,f in [(5937,90),(5995,270)]:
  if all((x+dx,z+dz) in mt for dx in [-1,0,1] for dz in [-2,0,2]):
   booth(x+.5,gT+1,z+.5,f,'craft',i,False);light(x,gT+5,z)
# A plaque directly on the south-facing facade, oriented toward Passarela.
display((5957.5,gT+6.8,-11699.8),(15,1.5,.16),'smooth_sandstone')
text_display((5957.5,gT+6.4,-11699.69),'MERCADO THALES FERRAZ',.95,0,'dark_gray')
# Passarela das Flores, covered pedestrian corridor. Use narrow central linkage only.
tag='passarela_das_flores';gP=-1578
for z in range(-11698,-11659):
 for x in range(5962,5973):
  block(x,gP,z,'polished_granite' if x%3!=0 else 'smooth_sandstone')
  for y in range(gP+1,-1562):block(x,y,z,'air')
  # Rounded translucent canopy, tiled yellow trim.
  off=abs(x-5967);ry=gP+6+round(3*math.sqrt(max(0,1-(off/5.5)**2)))
  block(x,ry,z,'white_stained_glass' if x in (5965,5966,5968,5969) else 'smooth_sandstone')
  if z%6==0:block(x,ry-1,z,'stripped_spruce_wood')
  if x in (5962,5972) and z%6==0:
   for y in range(gP+1,gP+6):block(x,y,z,'stripped_spruce_wood')
for i,z in enumerate(range(-11693,-11662,5)):
 for x,f in [(5963.8,90),(5971.2,270)]:booth(x,gP+1,z+.5,f,'flowers',i,False)
 light(5967,gP+6,z)
for z in [-11697.7,-11659.3]:
 display((5967.5,gP+5.6,z),(9,1.2,.19),'white_concrete')
 text_display((5967.5,gP+5.24,z+.12),'PASSARELA DAS FLORES',.78,0,'blue')
 text_display((5967.5,gP+5.24,z-.12),'PASSARELA DAS FLORES',.78,180,'blue')
# Former Albano Franco, now Maria Virgínia Leite Franco. Use mapped polygon of actual existing roof.
tag='maria_virginia_leite_franco';ma=select_mask((5895,6025,-11985,-11840),-1570)
gA=-1578
# 3 steel barrel vaults across 115 m footprint; clear the original artificial floor layers.
bay_centers=[5921.5,5960.5,5999.5]
def roof_y(x):
 d=min(abs(x+.5-c) for c in bay_centers);return gA+7+round(7*math.sqrt(max(0,1-(d/19.5)**2)))
for x,z in sorted(ma):
 edge=any((x+dx,z+dz) not in ma for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])
 block(x,gA,z,'smooth_stone' if (x//4+z//4)%2 else 'polished_andesite')
 for y in range(gA+1,-1569):block(x,y,z,'air')
 y=roof_y(x)
 # Light metal panels and long translucent daylight strips in each bay.
 d=min(abs(x+.5-c) for c in bay_centers)
 b='white_stained_glass' if d<=2.0 else ('light_gray_concrete' if x%3 else 'smooth_stone')
 block(x,y,z,b)
 # Connect steps to prevent rain/weather gaps.
 for dx in [-1,1]:
  if (x+dx,z) in ma:
   for yy in range(min(y,roof_y(x+dx)),y):block(x,yy,z,b)
 if edge:
  horizontal=(x,z+1) not in ma or (x,z-1) not in ma;mod=(x if horizontal else z)%8
  if mod in [0,1]:
   for yy in range(gA+1,gA+7):block(x,yy,z,'brown_terracotta' if yy>gA+1 else 'polished_andesite')
  elif mod in [2,7]:
   for yy in range(gA+1,gA+4):block(x,yy,z,'white_concrete')
  for yy in range(gA+5,gA+7):block(x,yy,z,'brown_terracotta')
  if horizontal:
   for yy in range(gA+7,y):block(x,yy,z,'gray_stained_glass' if mod%3 else 'brown_terracotta')
# Metal ribbed roof, exposed trusses under barrel vaults; approx. every 12m.
for z in range(-11973,-11842,12):
 for c in bay_centers:
  xx=round(c)
  if (xx,z) not in ma:continue
  points=[]
  for x in range(round(c-19),round(c+19)+1,3):
   if (x,z) in ma:points.append((x+.5,roof_y(x)-.35,z+.5))
  for a,b in zip(points,points[1:]):beam(a,b,.22,'brown_terracotta')
  if len(points)>6:
   a=(points[0][0],gA+6.2,z+.5);b=(points[-1][0],gA+6.2,z+.5)
   beam(a,b,.22,'brown_terracotta')
   for i,p in enumerate(points[1:-1:2]):
    beam((p[0]+(-2 if i%2==0 else 2),gA+6.2,z+.5),p,.16,'brown_terracotta')
   for p in (a,b):
    # load bearing columns, sturdy and visible
    x=int(p[0]);block(x,gA+1,z,'polished_andesite')
    for y in range(gA+2,gA+7):block(x,y,z,'brown_terracotta')
 light(xx,gA+5,z)
# Floor stalls: space for broad main aisles; distribute produce and seafood by hall.
idx=0
for z in range(-11964,-11851,10):
 for x in range(5910,6013,9):
  if (x//9)%3==0:continue
  if not all((x+dx,z+dz) in ma for dx in range(-2,3) for dz in range(-2,3)):continue
  if abs(x-5960)<5 or abs(z+11918)<5:continue
  typ='fish' if x>5981 else 'spice' if x<5936 and idx%2 else 'fruit'
  # For FPS, spaced stalls with simple sub-block wares; keep aisles wide.
  booth(x+.5,gA+1,z+.5,0 if (z//10)%2==0 else 180,typ,idx,idx%4==0)
  light(x,gA+4,z);idx+=1
# Public entrance signage, location separate from road.
for x,z,f in [(5960,-11979.75,180),(5954,-11843.65,0)]:
 display((x+.5,gA+6.3,z),(24,1.4,.18),'white_concrete')
 text_display((x+.5,gA+5.88,z+(.12 if f==0 else -.12)),'MERCADO MARIA VIRGÍNIA LEITE FRANCO',.95,f,'dark_gray')
# Legacy recognition sign.
text_display((5960.5,gA+4.9,-11979.87),'ANTIGO MERCADO ALBANO FRANCO',.70,180,'white')
# Persist and validate.
print('counts',counts,flush=True)
changed=sum(c.edits for c in W.chunks.values())
records=W.write('stage')
result={'base':'v2.1.0','base_sha256':'7fd485cd4ad298c5dc3b66788c72b0dad8fb122fc0439c59e5cd7c69593ef4e1','terrain_chunks':sum(k=='region' for k,*_ in records),'entity_chunks':sum(k=='entities' for k,*_ in records),'block_edit_operations':changed,'new_block_displays':len(displays),'new_text_displays':sum(v for k,v in counts.items() if k.endswith('_text')),'counts':dict(counts),'thales_footprint_m2':len(mt),'albano_footprint_m2':len(ma),'coordinates':{'antonio':[5967,-11632],'thales':[5967,-11732],'flowers':[5967,-11678],'albano':[5960,-11920]}}
# verify each on-disk changed payload, UUID uniqueness, untouched terrain chunk positions.
uids=[]
for kind,cx,cz,old,new in records:
 raw=read_region_chunk(W.region(cx,cz,kind),cx,cz);assert raw==new
 if kind=='entities':
  d=Reader(raw).root()[1]
  for e in listv(d,'Entities'):
   if 'aracaju_v22' in listv(e,'Tags'):uids.append(get(e,'UUID'))
assert len(set(uids))==len(uids)==len(displays)+result['new_text_displays']
result['verified_new_entity_uuids']=len(uids)
result['affected_files']=sorted({str(W.region(cx,cz,k).relative_to(W.root)) for k,cx,cz,_,_ in records})
Path('market_validation.json').write_text(json.dumps(result,indent=2))
Path('displays.json').write_text(json.dumps(displays))
print(json.dumps(result,indent=2),flush=True)
