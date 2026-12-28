from routes import *
results=json.loads((P/'routes.json').read_text())
for key,kinds in PREFER.items():
 if key not in ('aruana','farol','sementeira','por_do_sol','santo'):continue
 a=np.load(OUT/f'{key}.npz');g,h=a['g'],a['h'];x0,z0=int(a['x0']),int(a['z0']);cx,cz=int(a['cx'])-x0,int(a['cz'])-z0
 used=[]
 for kind in kinds:
  if any(r['id']==key+'_'+kind for r in results):continue
  found=capsule_route(g,h,cx,cz,kind,used)
  if not found:print(key,kind,'no safe alternative',flush=True);continue
  (frame,y,yaw,length,checks),mid,pp,safe=found;used.append(mid)
  dist=np.min(np.hypot(frame[:,0]-cx,frame[:,1]-cz));i=int(np.argmin(np.hypot(frame[:,0]-cx,frame[:,1]-cz)))
  frame,y,yaw=(np.roll(v,-i,axis=0) for v in (frame,y,yaw))
  frames=[{'x':round(float(x+x0+.5),3),'y':round(float(yy),3),'z':round(float(z+z0+.5),3),'yaw':round(float(ya),2)} for (x,z),yy,ya in zip(frame,y,yaw)]
  if kind in ('bus','cart'):frames=[frames[0]]*16+frames
  results.append({'id':key+'_'+kind,'area':key,'kind':kind,'length_m':round(length,1),'closest_landmark_m':round(float(dist),1),'swept_samples':checks,'dwell_frames':16 if kind in ('bus','cart') else 0,'frames':frames})
  (P/'routes.json').write_text(json.dumps(results,separators=(',',':')))
  print(key,kind,'length',round(length),'closest',round(dist),'frames',len(frames),flush=True)
