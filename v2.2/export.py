from nbt import *
import json,sys
from scipy.spatial.transform import Rotation
W=World('package/saves/Aracaju Ultimate')
views={
 'antonio':(5870,6090,-11732,-11535,-1583,-1535),
 'thales':(5909,6030,-11785,-11648,-1583,-1551),
 'albano':(5888,6033,-12000,-11829,-1583,-1553),
 'flowers':(5952,5983,-11705,-11651,-1582,-1560)
}
for name,(x0,x1,z0,z1,y0,y1) in views.items():
 colors=['air'];lookup={'air':0};v=np.zeros((x1-x0,y1-y0,z1-z0),np.int16)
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
    if 'light' in s.names:
     for yy,zz,xx in zip(*np.where(np.isin(a,[i for i,n in enumerate(s.names) if n=='light']))):
      lights.append((int(xs+xx),int(ys+yy),int(zs+zz)))
   raw=read_region_chunk(W.region(cx,cz,'entities'),cx,cz)
   if raw:
    _,d=Reader(raw).root()
    for e in listv(d,'Entities'):
     typ=get(e,'id','');p=listv(e,'Pos')
     if not (x0-3<=p[0]<=x1+3 and z0-3<=p[2]<=z1+3 and y0<=p[1]<=y1):continue
     if typ=='minecraft:block_display':
      tr=get(e,'transformation');q=listv(tr,'left_rotation');t=listv(tr,'translation');s=listv(tr,'scale');qr=listv(tr,'right_rotation')
      if not q or not s:continue
      ents.append({'p':p,'t':t,'s':s,'q':q,'qr':qr,'b':get(get(e,'block_state'),'Name').split(':')[-1]})
     elif typ=='minecraft:text_display':
      texts.append({'p':p,'r':listv(e,'Rotation'),'text':get(e,'text'),'scale':listv(get(e,'transformation'),'scale')})
 np.savez_compressed(name+'.npz',v=v,names=np.array(colors),origin=np.array([x0,y0,z0]))
 Path(name+'.json').write_text(json.dumps({'lights':lights,'entities':ents,'texts':texts}))
 print(name,v.shape,len(colors),len(ents),len(lights),flush=True)
