from nbt import *
import json
W=World('package/saves/Aracaju Ultimate')
views={
 'aruana_dining': ((2854,2878,1646,1663,-1578,-1568),(2870.5,-1575.38,1652.5),(2863.8,-1576.0,1655.8),18,'interior'),
 'aruana_room': ((2845,2857,1675,1686,-1578,-1570),(2851.5,-1575.45,1679.5),(2851,-1576.5,1682.5),15,'interior'),
 'pitu_dining': ((6464,6497,-3380,-3349,-1579,-1571),(6484.5,-1576.38,-3363.5),(6480.1,-1576.7,-3358.5),18,'interior'),
 'generic_interior': ((5395,5417,-11005,-10991,-1577,-1572),(5405.5,-1574.38,-10998.5),(5400.0,-1575.05,-10996.2),17,'interior'),
 'icone_cutaway': ((4339,4362,-8027,-8002,-1576,-1569),(4370,-1558,-8037),(4351,-1573,-8014),29,'cutaway'),
}
import sys
for name,(bounds,cam,target,lens,kind) in views.items():
 if len(sys.argv)>1 and name not in sys.argv[1:]:continue
 x0,x1,z0,z1,y0,y1=bounds;colors=['air'];lookup={'air':0};v=np.zeros((x1-x0,y1-y0,z1-z0),np.int16)
 lights=[];ents=[];texts=[]
 for cx in range(x0//16,(x1-1)//16+1):
  for cz in range(z0//16,(z1-1)//16+1):
   ch=W.chunk(cx,cz)
   for sy in range(y0//16,(y1-1)//16+1):
    if sy not in ch.sections:continue
    s=ch.sections[sy];table=[]
    for n in s.names:
     if n in AIR:n='air'
     if n not in lookup:lookup[n]=len(colors);colors.append(n)
     table.append(lookup[n])
    xs=max(x0,cx*16);xe=min(x1,cx*16+16);zs=max(z0,cz*16);ze=min(z1,cz*16+16);ys=max(y0,sy*16);ye=min(y1,sy*16+16)
    a=s.decode()[ys-sy*16:ye-sy*16,zs-cz*16:ze-cz*16,xs-cx*16:xe-cx*16]
    v[xs-x0:xe-x0,ys-y0:ye-y0,zs-z0:ze-z0]=np.array(table)[a].transpose(2,0,1)
    for pi,block in enumerate(s.names):
     if not any(k in block for k in ('_carpet','_slab','_stairs')) and block not in ('ladder','flower_pot'):continue
     props={k:get(v,'Name',v[1]) if isinstance(v[1],dict) else v[1] for k,v in get(s.palette[pi],'Properties',{}).items()}
     for yy,zz,xx in zip(*np.where(a==pi)):
      X,Y,Z=xs+xx,ys+yy,zs+zz
      def cub(center,size,mat):
       ents.append({'p':list(center),'t':[-float(t)/2 for t in size],'s':list(size),'q':[0,0,0,1],'qr':[0,0,0,1],'b':mat})
      v[X-x0,Y-y0,Z-z0]=0
      if block.endswith('_carpet'):cub((X+.5,Y+.03125,Z+.5),(1,.0625,1),block.replace('_carpet','_wool'))
      elif block.endswith('_slab'):
       t=props.get('type','bottom');h=1 if t=='double' else .5
       cub((X+.5,Y+(.5 if h==1 else .75 if t=='top' else .25),Z+.5),(1,h,1),block.replace('_slab','') if not block.endswith('wood_slab') else block)
      elif block.endswith('_stairs'):
       facing=props.get('facing','north');top=props.get('half')=='top';mat=block.replace('_stairs','_planks') if block.split('_')[0] in ('oak','spruce','birch','dark','jungle','acacia') else block.replace('_stairs','')
       cub((X+.5,Y+(.75 if top else .25),Z+.5),(1,.5,1),mat)
       dx,dz={'north':(0,-1),'south':(0,1),'west':(-1,0),'east':(1,0)}.get(facing,(0,-1))
       cub((X+.5+dx*.25,Y+(.25 if top else .75),Z+.5+dz*.25),(.5 if dx else 1,.5,.5 if dz else 1),mat)
      elif block=='ladder':
       dx,dz={'north':(0,-1),'south':(0,1),'west':(-1,0),'east':(1,0)}.get(props.get('facing'),(0,-1))
       # Ladder sits on face of the solid supporting block.
       for h in [.17,.5,.83]:cub((X+.5-dx*.43,Y+h,Z+.5-dz*.43),(.09 if dx else .82,.07,.09 if dz else .82),'oak_planks')
       for sign in [-1,1]:cub((X+.5-dx*.43+dz*sign*.35,Y+.5,Z+.5-dz*.43+dx*sign*.35),(.09,1,.09),'oak_planks')
      else:cub((X+.5,Y+.15,Z+.5),(.34,.30,.34),'terracotta')
    if 'light' in s.names:
     for yy,zz,xx in zip(*np.where(np.isin(a,[i for i,n in enumerate(s.names) if n=='light']))):lights.append((int(xs+xx),int(ys+yy),int(zs+zz)))
   raw=read_region_chunk(W.region(cx,cz,'entities'),cx,cz)
   if raw:
    _,d=Reader(raw).root()
    for e in listv(d,'Entities'):
     typ=get(e,'id','');p=listv(e,'Pos')
     if not (x0<=p[0]<x1 and z0<=p[2]<z1 and y0<=p[1]<y1):continue
     if typ=='minecraft:block_display':
      tr=get(e,'transformation');q=listv(tr,'left_rotation');t=listv(tr,'translation');s=listv(tr,'scale');qr=listv(tr,'right_rotation')
      if not q or not s:continue
      ents.append({'p':p,'t':t,'s':s,'q':q,'qr':qr,'b':get(get(e,'block_state'),'Name').split(':')[-1]})
     elif typ=='minecraft:text_display':
      texts.append({'p':p,'r':listv(e,'Rotation'),'text':get(e,'text'),'scale':listv(get(e,'transformation'),'scale')})
 # Cross-section illustrates existing two story interior; strip the viewing wall
 # and crop the upper ceiling, leaving floor plates and other walls.
 if kind=='cutaway':
  for x in range(x1-x0):
   for z in range(z1-z0):
    if x>=x1-x0-2 or z<3:
     for yy in [-1575,-1574,-1572,-1571]:v[x,yy-y0,z]=0
  v[:,-1,:]=0
 # interior cropped cameras remain inside geometry; no fictitious furniture.
 np.savez_compressed(name+'.npz',v=v,names=np.array(colors),origin=np.array([x0,y0,z0]))
 Path(name+'.json').write_text(json.dumps({'lights':lights,'entities':ents,'texts':texts,'cam':cam,'target':target,'lens':lens,'kind':kind}))
 print(name,v.shape,len(ents),len(lights))
