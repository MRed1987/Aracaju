from details import plan,SOLID,FLOOR
from survey51 import BASE
import rebuild as prev
from rebuild import *
from preview import iso,font,C
from PIL import Image,ImageDraw
prev.OUT='Aracaju_Coberturas_v5.1.0.zip'
C.update(blue_concrete=(45,48,143),dark_prismarine_slab=(33,73,65),smooth_quartz=(240,237,228),chiseled_quartz_block=(189,186,177),smooth_quartz_slab=(239,236,226),brick_slab=(158,85,71),cut_sandstone_slab=(225,210,161))
def view(a,h,path,name):
 x,y,z=h['positions'][0];dx,dz=h.get('normal',(1,0))
 rot={(1,0):0,(0,1):1,(-1,0):2,(0,-1):3}[dx,dz]
 im=Image.new('RGB',(1800,982),'#102e34');dr=ImageDraw.Draw(im)
 dr.text((44,26),name,font=font(39,True),fill='white')
 kind=dict(tank="Caixa d’água",ac="Ar-condicionado",shade="Brise",canopy="Marquise")[h['kind']]
 dr.text((46,88),f'{kind}   /   X {x}   Y {y}   Z {z}',font=font(24),fill='#b9d1da')
 for i in range(2):
  dr.text((44+i*890,145),['v5.0   /   Antes','v5.1   /   Depois'][i],font=font(26,True),fill='#f2e5ca')
  iso(im,(15+i*890,180,890+i*890,900),a,x-4,x+5,z-4,z+5,y-3,y+3,bool(i),rotate=rot)
 dr.text((44,920),'Projeção dos blocos salvos   /   Cores e formas aproximadas',font=font(22),fill='#b9d1da')
 im.save(path)
def visit(a,h,world):
 x,y,z=h['positions'][0];tank=h['kind']=='tank'
 for dx,dz in ([(1,0),(0,1),(-1,0),(0,-1)] if tank else [h['normal']]):
  for i in range(6,1,-1):
   u,w=x+i*dx,z+i*dz
   if a.lock[w-a.z0,u-a.x0] or a.road[w-a.z0,u-a.x0]:continue
   g=h['at'][1]+int(tank)
   if world.get(u,g-1,w) not in FLOOR:continue
   if not all(world.get(u,j,w)=='air' and (u,j,w) not in a.plan for j in (g,g+1,g+2)):continue
   if not all(world.get(u-dx*q,y,w-dz*q)=='air' for q in range(1,i)):continue
   yaw={(1,0):90,(-1,0):-90,(0,1):180,(0,-1):0}[dx,dz]
   return [u,g,w,yaw,15 if tank else -15]
def build(base,work):
 assert sha(base)==BASE
 overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 archive=zipfile.ZipFile(base);meta=json.loads((work/'audit.json').read_text())
 assert len(meta)==50
 edits={};tests={};streets={};counts=collections.Counter();pictures=collections.Counter()
 world=Saved(archive,work/'partial')
 def check(k,pos,expected,kind,props=None):
  if pos in tests:assert tests[pos]['expected']==expected;return
  tests[pos]=dict(site=k,pos=pos,label=kind,expected=expected,state_properties=props or {})
 for k,r in meta.items():
  with np.load(work/(k+'.npz')) as data:
   v,n,e=extract(world,r['bounds'])
   assert np.array_equal(v,data['v']) and list(n)==list(data['names']) and len(e)==r['entities']
   a=plan(k,r,data,world)
  assert not set(edits)&set(a.plan)
  edits.update(a.plan)
  streets[k]=dict(r,stats=a.stats,records=a.records)
  for h in a.records:
   kind=h['kind'];counts[kind]+=1
   point=visit(a,h,world)
   if point:
    h['visit']=point;u,g,w,_,_=point
    for j in (g,g+1):check(k,(u,j,w),'air','viewpoint')
   if pictures[kind]<2:
    pictures[kind]+=1;(overlay/'previews').mkdir(exist_ok=True)
    view(a,h,overlay/'previews'/f'Aracaju_v5.1_{kind}_{pictures[kind]}.png',r['street'])
   if kind in ('ac','canopy'):
    X,Y,Z=h['at']
    for j in (Y,Y+1):
     b=world.get(X,j,Z);assert b.endswith('_door');check(k,(X,j,Z),b,'door')
   for p in h['positions']:
    x,y,z=p;block,props=a.plan[p]
    assert not (a.lock[z-a.z0,x-a.x0] or a.road[z-a.z0,x-a.x0])
    assert get(state_at(world.chunk(x//16,z//16),x,y,z),'Name')=='minecraft:air'
    if kind=='tank':
     assert world.get(x,h['at'][1],z) in SOLID
    else:
     dx,dz=h['normal'];assert world.get(x-dx,y,z-dz) in SOLID
     assert all(world.get(x,j,z)=='air' for j in (h['at'][1],h['at'][1]+1))
    check(k,p,block,kind,props)
  print(k,r['street'],len(a.plan),flush=True)
 assert len(pictures)==4 and len(edits)==sum(len(h['positions']) for r in streets.values() for h in r['records'])
 stats,retired,changed=verify_terrain(world,root,edits,{})
 assert not retired and changed==set(edits)
 name,nb=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root()
 get(nb,'Data')['LevelName']=T(8,'Aracaju 1:1 — Coberturas v5.1.0')
 (root/'level.dat').write_bytes(gzip.compress(encode(name,nb)))
 verified=dict(stats,**counts,changed_entity_regions=0,surveyed=len(meta),changed_streets=sum(bool(r['records']) for r in streets.values()),visits=sum('visit' in h for r in streets.values() for h in r['records']),checks=len(tests))
 report=dict(verified_stats=verified,streets=streets,test_samples=list(tests.values()),signs=[],fish=[])
 put(work/'residential_validation.json',report);put(overlay/'coberturas51_validation.json',report)
 print('VERIFIED',verified)
if __name__=='__main__':
 (build if sys.argv[1]=='build' else prev.package)(Path(sys.argv[2]),Path(sys.argv[3]))
