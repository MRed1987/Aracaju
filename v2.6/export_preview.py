"""Offline representation of the actual saved Ícone street geometry with a valid red-phase snapshot."""
from pathlib import Path
import math,json,sys
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'v24'));from nbt import *
B=P.parent/'v24/package/saves/Aracaju Ultimate';PRE=P.parent/'v25/overlay/saves/Aracaju Ultimate';O=P/'overlay/saves/Aracaju Ultimate';W=World(B)
plan=json.loads((P/'overlay/City_life_plan.json').read_text());R={r['id']:r for r in json.loads((P.parent/'v25/routes.json').read_text())}
geo=json.loads((P/'model_geometry.json').read_text());oldgeo=json.loads((P.parent/'v25/model_geometry.json').read_text());walks={w['id']:w for w in json.loads((P/'overlay/City_life_walk_routes.json').read_text())}
s=next(s for s in plan['signals'] if s['route']=='icone_bus');b=next(s for s in plan['stops'] if s['route']=='icone_bus')
x0,x1,z0,z1,y0,y1=4303,4390,-8080,-7975,-1581,-1512
names=['air'];lookup={'air':0};v=np.zeros((x1-x0,y1-y0,z1-z0),np.int16)
ents=[];texts=[]
for cx in range(x0//16,(x1-1)//16+1):
 for cz in range(z0//16,(z1-1)//16+1):
  ch=W.chunk(cx,cz)
  for sy in range(y0//16,(y1-1)//16+1):
   if sy not in ch.sections:continue
   sec=ch.sections[sy];table=[]
   for n in sec.names:
    if n in AIR:n='air'
    if n not in lookup:lookup[n]=len(names);names.append(n)
    table.append(lookup[n])
   xs=max(x0,cx*16);xe=min(x1,cx*16+16);zs=max(z0,cz*16);ze=min(z1,cz*16+16);ys=max(y0,sy*16);ye=min(y1,sy*16+16)
   a=sec.decode()[ys-sy*16:ye-sy*16,zs-cz*16:ze-cz*16,xs-cx*16:xe-cx*16]
   v[xs-x0:xe-x0,ys-y0:ye-y0,zs-z0:ze-z0]=np.array(table)[a].transpose(2,0,1)
  name=f'r.{cx//32}.{cz//32}.mca';src=next((d/'entities'/name for d in (O,PRE,B) if (d/'entities'/name).exists()),None)
  raw=read_region_chunk(src,cx,cz) if src else None
  if raw:
   for e in listv(Reader(raw).root()[1],'Entities'):
    typ=get(e,'id','');p=listv(e,'Pos')
    if not (x0<=p[0]<x1 and z0<=p[2]<z1 and y0<=p[1]<y1):continue
    if typ=='minecraft:block_display':
     tr=get(e,'transformation');q=listv(tr,'left_rotation');t=listv(tr,'translation');S=listv(tr,'scale');qr=listv(tr,'right_rotation')
     if not q or not S:continue
     ents.append({'p':p,'t':t,'s':S,'q':q,'qr':qr,'b':get(get(e,'block_state'),'Name').split(':')[-1]})
    elif typ=='minecraft:text_display':
     texts.append({'p':p,'r':listv(e,'Rotation'),'text':get(e,'text'),'scale':listv(get(e,'transformation'),'scale')})
# Convert original resource model cuboids to equivalent oriented boxes.
def model(n,p,yaw,scale=(1,1,1),old=False):
 g=(oldgeo if old else geo)[n];angle=math.radians(yaw+180);C,S=math.cos(angle),math.sin(angle)
 rot=np.array([[C,0,-S],[0,1,0],[S,0,C]])
 # model front -Z points in actual yaw heading; orientation coordinate approximation
 q=[0,-math.sin(angle/2),0,math.cos(angle/2)]
 for e in g:
  a=np.array(e['from'])*scale;B2=np.array(e['to'])*scale;size=B2-a;t=rot@a
  ents.append({'p':p,'t':t.tolist(),'s':size.tolist(),'q':q,'qr':[0,0,0,1],'b':e['material']})
# Red-phase illustration: bus at the actual tested gate, 2 pedestrians on their valid crossing lanes.
f=R['icone_bus']['frames'][s['hold_frame']];model('bus_green',[f['x'],f['y'],f['z']],f['yaw'],old=True)
p=s['pole'];model('signal_red',[p['x'],p['y'],p['z']],s['yaw'])
a=np.array(s['walk_start']);D=np.array(s['walk_end']);center=(a+D)/2;model('zebra',[float(center[0]),s['y'],float(center[1])],s['yaw'],((s['width_m']-.85)/6,1,1))
u=np.array(s['u']);v2=D-a
for j,(A,B2,delta) in enumerate(((a,D,.55),(D,a,-.55))):
 q=A+(B2-A)*.43+u*delta;yaw=math.degrees(math.atan2(-(B2-A)[0],(B2-A)[1]));style=(1+j*2)%5;model(f'person_{style}_{j}',[float(q[0]),s['y']+.005,float(q[1])],yaw)
model(b['type']+'_0',[b['x'],b['y'],b['z']],b['yaw'])
for p in plan['promenades']:
 if p['area']!='icone':continue
 w=walks[p['path']];f=w['frames'][(p['phase']+15)%len(w['frames'])];model('person_'+str(p['style'])+'_1',[f['x'],f['y'],f['z']],f['yaw'])
# Include other v2.5 automobiles actually located in this crop on their original route.
for p in json.loads((P.parent/'v25/overlay/Traffic_vehicles.json').read_text()):
 if p['route']=='icone_bus':continue
 if x0<=p['x']<x1 and z0<=p['z']<z1:
  f=R[p['route']]['frames'][p['phase']];model(p['model'],[p['x'],f['y'],p['z']],p['yaw'],old=True)
np.savez_compressed(P/'icone_street.npz',v=v,names=np.array(names),origin=np.array([x0,y0,z0]))
meta={'entities':ents,'texts':texts,'lights':[],'cam':[4364,-1557,-8061],'target':[4340,-1569,-8027],'lens':29,'kind':'external'}
(P/'icone_street.json').write_text(json.dumps(meta))
print(v.shape,len(ents),len(texts))
