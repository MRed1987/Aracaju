"""Original, vanilla block-display parts, dimensions in metres."""
import math,uuid,collections
from nbt import *
class Decor:
 def __init__(self,w):
  self.w=w;self.counts=collections.Counter();self.samples={};self.ids=set()
 def part(self,x,y,z,s,b,g,yaw=0,pitch=0):
  a=math.radians(yaw)/2;p=math.radians(pitch)/2
  # yaw then pitch; translation centres each rotated cuboid at its anchor.
  q=[math.cos(a)*math.sin(p),math.sin(a)*math.cos(p),-math.sin(a)*math.sin(p),math.cos(a)*math.cos(p)]
  qx,qy,qz,qw=q
  R=np.array([[1-2*(qy*qy+qz*qz),2*(qx*qy-qz*qw),2*(qx*qz+qy*qw)],[2*(qx*qy+qz*qw),1-2*(qx*qx+qz*qz),2*(qy*qz-qx*qw)],[2*(qx*qz-qy*qw),2*(qy*qz+qx*qw),1-2*(qx*qx+qy*qy)]])
  t=-R@(np.array(s)/2)
  i=uuid.uuid5(uuid.NAMESPACE_URL,f'aracaju-v29/{g}/{self.counts[g]}');assert i not in self.ids;self.ids.add(i)
  e={'id':T(8,'minecraft:block_display'),'UUID':T(11,i.bytes),'Pos':T(9,(6,[float(x),float(y),float(z)])),'Rotation':T(9,(5,[0.,0.])),'Tags':T(9,(8,['aracaju_v29','aruana_'+g])),'Invulnerable':T(1,1),'NoGravity':T(1,1),'block_state':T(10,state(b)),'transformation':T(10,{'translation':T(9,(5,t.tolist())),'scale':T(9,(5,list(s))),'left_rotation':T(9,(5,q)),'right_rotation':T(9,(5,[0.,0.,0.,1.]))}),'billboard':T(8,'fixed'),'view_range':T(5,.65),'width':T(5,max(2.,float(max(s))*2)),'height':T(5,max(2.,float(max(s))*2)),'shadow_radius':T(5,0.)}
  self.w.add_entity(x,z,e);self.counts[g]+=1
  if g not in self.samples:self.samples[g]={'uuid':str(i),'pos':[x,y,z],'block':b}
 def local(self,x,y,z,yaw,g):
  a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
  def f(u,h,v,size,b,pitch=0,rot=0):self.part(x+u*c+v*s,y+h,z-u*s+v*c,size,b,g,yaw+rot,pitch)
  return f
 def bed(self,x,y,z,yaw=0,g='guestroom'):
  f=self.local(x,y,z,yaw,g);wood='spruce_planks'
  f(0,.19,0,(1.83,.34,2.14),wood)
  for u in [-.81,.81]:
   for v in [-.94,.94]:f(u,.08,v,(.12,.16,.12),'dark_oak_planks')
  f(0,.43,0,(1.76,.20,2.05),'white_wool');f(0,.565,-.31,(1.78,.09,1.42),'white_wool')
  f(0,.62,-.80,(1.82,.065,.37),'cyan_terracotta')
  for u in [-.45,.45]:f(u,.61,.72,(.74,.19,.41),'white_wool')
  f(0,.72,1.06,(1.95,1.05,.14),wood)
  for u in np.linspace(-.9,.9,12):f(float(u),.91,1.15,(.07,.62,.045),'dark_oak_planks')
  for u in [-1.17,1.17]:
   f(u,.30,.68,(.46,.57,.53),wood);f(u,.61,.68,(.49,.07,.56),'smooth_sandstone');f(u,.79,.68,(.08,.29,.08),'dark_oak_planks');f(u,.98,.68,(.32,.23,.32),'white_wool')
 def desk(self,x,y,z,yaw=0,g='guestroom'):
  f=self.local(x,y,z,yaw,g);wood='spruce_planks'
  f(0,.77,0,(1.32,.09,.58),wood)
  for u in [-.59,.59]:
   for v in [-.22,.22]:f(u,.37,v,(.09,.74,.09),wood)
  f(.28,1.08,.23,(.68,.37,.075),'black_concrete');f(.28,.89,.23,(.19,.07,.17),'gray_concrete')
  f(-.33,.87,0,(.23,.09,.27),'white_terracotta')
  f(-.46,.92,.16,(.10,.18,.10),'terracotta')
  f(-.18,.92,.16,(.10,.20,.10),'white_stained_glass')
 def chair(self,x,y,z,yaw=0,g='dining',cushion='white_wool'):
  f=self.local(x,y,z,yaw,g);wood='dark_oak_planks'
  for u in [-.23,.23]:
   for v in [-.23,.23]:f(u,.22,v,(.075,.44,.075),wood)
  f(0,.46,0,(.57,.10,.55),wood);f(0,.53,0,(.51,.055,.48),cushion)
  for u in [-.23,.23]:f(u,.78,.26,(.075,.66,.075),wood)
  for h in [.66,.78,.90,1.02]:f(0,h,.26,(.52,.055,.055),wood)
 def table(self,x,y,z,g='dining',linen=False):
  f=self.local(x,y,z,0,g);wood='spruce_planks'
  for u in [-.47,.47]:
   for v in [-.47,.47]:f(u,.35,v,(.10,.70,.10),wood)
  f(0,.76,0,(1.30,.12,1.30),wood)
  if linen:f(0,.835,0,(1.15,.025,1.15),'white_wool')
  for yaw,dx,dz in [(90,-1.,0),(-90,1.,0),(180,0,-1.),(0,0,1.)]:
   self.chair(x+dx,y,z+dz,yaw,g)
   f(dx*.43,.845,dz*.43,(.30,.035,.30),'smooth_quartz');f(dx*.34,.88,dz*.34,(.20,.025,.20),'white_terracotta')
   f(dx*.32-dz*.37,.91,dz*.32+dx*.37,(.12,.17,.12),'white_stained_glass')
   f(dx*.48+dz*.23,.85,dz*.48-dx*.23,(.032,.034,.18),'iron_block',rot=yaw)
  f(0,.92,0,(.14,.18,.14),'terracotta');f(0,1.09,0,(.20,.17,.20),'azalea_leaves')
 def lounger(self,x,y,z,yaw=0,g='pool_deck'):
  f=self.local(x,y,z,yaw,g);wood='spruce_planks'
  for u in [-.30,.30]:
   for v in [-.80,.70]:f(u,.18,v,(.09,.36,.10),'dark_oak_planks')
  f(0,.38,-.29,(.77,.12,1.33),wood)
  for v in np.linspace(-.88,.27,12):f(0,.47,float(v),(.71,.055,.088),'white_wool')
  f(0,.72,.68,(.78,.11,.86),wood,pitch=-32)
  f(0,.80,.69,(.68,.08,.78),'white_wool',pitch=-32)
  f(0,1.02,.91,(.51,.10,.21),'light_blue_wool',pitch=-32)
 def parasol(self,x,y,z,g='pool_deck'):
  f=self.local(x,y,z,0,g);f(0,.08,0,(.40,.16,.40),'smooth_sandstone');f(0,1.23,0,(.09,2.4,.09),'dark_oak_planks')
  # octagonal sloping canopy comprises tightly spaced concentric strips.
  for k in range(8):
   a=k*math.pi/4;c,s=math.cos(a),math.sin(a)
   for ring in range(7):
    r=.12+ring*.21;h=2.63-r*.225
    self.part(x+r*c,y+h,z+r*s,(.23,.075,max(.1,2*r*math.tan(math.pi/8)+.055)),'white_wool',g,-math.degrees(a))
   self.part(x+1.31*c,y+2.18,z+1.31*s,(.09,.09,1.03),'spruce_planks',g,-math.degrees(a))
  f(0,2.68,0,(.15,.17,.15),'spruce_planks')
 def planter(self,x,y,z,g='garden'):
  f=self.local(x,y,z,0,g);f(0,.24,0,(.52,.47,.52),'terracotta');f(0,.50,0,(.46,.06,.46),'brown_terracotta')
  f(0,.82,0,(.07,.63,.07),'jungle_log')
  for a in range(6):
   t=a*math.pi/3;self.part(x+.22*math.cos(t),y+.96,z+.22*math.sin(t),(.57,.13,.21),'azalea_leaves',g,-math.degrees(t))
 def lantern(self,x,y,z,g='garden'):
  f=self.local(x,y,z,0,g);f(0,.13,0,(.33,.25,.33),'smooth_sandstone');f(0,.51,0,(.12,.75,.12),'dark_oak_planks')
  f(0,.94,0,(.25,.25,.25),'shroomlight');f(0,1.11,0,(.34,.08,.34),'dark_oak_planks')
  for u in [-.12,.12]:
   for v in [-.12,.12]:f(u,.94,v,(.045,.30,.045),'dark_oak_planks')
 def bathroom(self,x,y,z,yaw=0,g='bathroom'):
  f=self.local(x,y,z,yaw,g)
  f(0,.34,0,(1.30,.65,.56),'spruce_planks');f(0,.69,0,(1.36,.09,.60),'smooth_quartz')
  f(0,.77,-.03,(.56,.16,.43),'quartz_block');f(0,.85,-.03,(.36,.025,.28),'light_gray_concrete')
  f(0,1.02,.20,(.045,.32,.045),'iron_block');f(0,1.13,.15,(.045,.045,.18),'iron_block')
  f(0,1.43,.30,(.88,.66,.045),'light_gray_stained_glass');f(.51,.81,.04,(.12,.20,.12),'white_wool')
 def sofa(self,x,y,z,yaw=0,g='lobby'):
  f=self.local(x,y,z,yaw,g);wood='dark_oak_planks'
  f(0,.24,0,(2.25,.40,.85),wood)
  for u in [-.69,0,.69]:
   f(u,.48,0,(.65,.18,.72),'white_wool');f(u,.78,.35,(.66,.48,.16),'white_wool')
  for u in [-1.08,1.08]:f(u,.59,0,(.17,.43,.85),wood)
  f(0,.44,-1.03,(1.25,.10,.64),'spruce_planks')
  for u in [-.50,.50]:
   for v in [-1.26,-.80]:f(u,.20,v,(.09,.40,.09),wood)
