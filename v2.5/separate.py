from routes import *
from scipy.spatial import cKDTree
R=json.loads((P/'routes.json').read_text())
for id in ['arcos_car','mercado_car']:
 base=next(r for r in R if r['id']==id);R.remove(base);key=base['area'];kind=base['kind']
 a=np.load(OUT/f'{key}.npz');g,h=a['g'].copy(),a['h'];x0,z0=int(a['x0']),int(a['z0']);cx,cz=int(a['cx'])-x0,int(a['cz'])-z0
 z,x=np.indices(g.shape)
 # Avoid all nearby trajectories by 8 m before routing, including turns and parked dwell.
 for r in R:
  coords=np.array([(f['x']-x0-.5,f['z']-z0-.5) for f in r['frames']]);mn=coords.min(0);mx=coords.max(0)
  if mx[0]<-10 or mx[1]<-10 or mn[0]>g.shape[1]+10 or mn[1]>g.shape[0]+10:continue
  dist=cKDTree(coords).query(np.column_stack([x.ravel(),z.ravel()]))[0].reshape(g.shape);g[dist<7]=4
 found=route_candidates(g,h,cx,cz,kind,[]) or capsule_route(g,h,cx,cz,kind,[])
 if not found:print(id,'removed due to overlapping paths',flush=True);continue
 (frame,y,yaw,length,checks),mid,pp,safe=found
 dist=np.min(np.hypot(frame[:,0]-cx,frame[:,1]-cz));i=int(np.argmin(np.hypot(frame[:,0]-cx,frame[:,1]-cz)))
 if dist>195:print(id,'removed due to overlapping paths; alternate too far',flush=True);continue
 frame,y,yaw=(np.roll(v,-i,axis=0) for v in (frame,y,yaw))
 frames=[{'x':round(float(x+x0+.5),3),'y':round(float(yy),3),'z':round(float(z+z0+.5),3),'yaw':round(float(ya),2)} for (x,z),yy,ya in zip(frame,y,yaw)]
 base.update(length_m=round(length,1),closest_landmark_m=round(float(dist),1),swept_samples=checks,frames=frames);R.append(base)
 print(id,'found separate route',round(length),flush=True)
(P/'routes.json').write_text(json.dumps(R,separators=(',',':')))
# Rebuild route map using final frames
maps=[]
for key in AREAS:
 a=np.load(OUT/f'{key}.npz');x0,z0=int(a['x0']),int(a['z0'])
 im=Image.open(OUT/f'{key}.png').convert('RGB');d=ImageDraw.Draw(im)
 for r in R:
  if r['area']!=key:continue
  coords=[(f['x']-x0-.5,f['z']-z0-.5) for f in r['frames']]
  color={'car':'#f4cb42','bus':'#39e4ff','cart':'#ff9673','boat':'#72f28c'}[r['kind']]
  d.line(coords+[coords[0]],fill=color,width=3);x,z=coords[0];d.ellipse((x-4,z-4,x+4,z+4),fill=color)
 im.thumbnail((400,400));d=ImageDraw.Draw(im);d.rectangle((0,0,400,21),fill='#19232c');d.text((8,5),key.upper(),fill='white');maps.append(im)
sheet=Image.new('RGB',(3*400,math.ceil(len(maps)/3)*400),'#19232c')
for i,im in enumerate(maps):sheet.paste(im,((i%3)*400,(i//3)*400))
sheet.save(P/'route_map.png')
print('TOTAL',len(R),sum(r['length_m'] for r in R),flush=True)
