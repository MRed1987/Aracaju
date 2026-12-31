from patios import plan,PAVING,FLOOR
from carport import garage
from survey52 import BASE
import rebuild as prev
from rebuild import *
from preview import iso,font,C
from PIL import Image,ImageDraw
prev.OUT='Aracaju_Patios_v5.2.0.zip'
C.update(jungle_leaves=(52,120,59),acacia_leaves=(85,130,54),flowering_azalea_leaves=(121,152,78),jungle_log=(117,79,47),acacia_log=(93,79,65),oak_log=(105,82,52),blue_concrete=(45,48,143),dark_prismarine_slab=(33,73,65),smooth_quartz=(240,237,228),chiseled_quartz_block=(189,186,177),smooth_quartz_slab=(239,236,226),brick_slab=(158,85,71),cut_sandstone_slab=(225,210,161))
def view(a,h,path,name):
 x,y,z=h['at'];dx,dz=h.get('normal',(1,0))
 rot={(1,0):0,(0,1):1,(-1,0):2,(0,-1):3}[dx,dz]
 im=Image.new('RGB',(1800,982),'#102e34');dr=ImageDraw.Draw(im)
 dr.text((44,26),name,font=font(39,True),fill='white')
 kind=dict(frame='Portal',garden="Jardim",threshold="Entrada",porch="Varanda",carport="Abrigo")[h['kind']]
 dr.text((46,88),f'{kind}   /   X {x}   Y {y}   Z {z}',font=font(24),fill='#b9d1da')
 for i in range(2):
  dr.text((44+i*890,145),['v5.1   /   Antes','v5.2   /   Depois'][i],font=font(26,True),fill='#f2e5ca')
  iso(im,(15+i*890,180,890+i*890,900),a,x-4,x+5,z-4,z+5,y-1,y+7,bool(i),rotate=rot)
 dr.text((44,920),'Projeção dos blocos salvos   /   Cores e formas aproximadas',font=font(22),fill='#b9d1da')
 im.save(path)
def visit(a,h,world,edits):
 x,y,z=h['at'];kind=h['kind']
 for dx,dz in ([(1,0),(0,1),(-1,0),(0,-1)] if kind=='garden' else [h['normal']]):
  for i in range(5,1,-1):
   u,w=x+i*dx,z+i*dz
   if a.lock[w-a.z0,u-a.x0] or a.road[w-a.z0,u-a.x0]:continue
   if world.get(u,y-1,w) not in FLOOR|PAVING:continue
   if not all(world.get(u,j,w)=='air' and (u,j,w) not in edits for j in (y,y+1)):continue
   if not all(world.get(u-dx*q,y+1,w-dz*q)=='air' for q in range(1,i)):continue
   yaw={(1,0):90,(-1,0):-90,(0,1):180,(0,-1):0}[dx,dz]
   return [u,y,w,yaw,25 if kind=='threshold' else 0]
def build(base,work):
 assert sha(base)==BASE
 overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 archive=zipfile.ZipFile(base);meta=json.loads((work/'audit.json').read_text())
 assert len(meta)==50
 drives=json.loads((work/'drives.json').read_text())
 meta.update(drives)
 keep=set()
 for filename in ['ruas50_validation.json','coberturas51_validation.json']:
  keep.update(tuple(t['pos']) for t in json.loads(archive.read(filename))['test_samples'])
 edits={};tests={};streets={};counts=collections.Counter();pictures=collections.Counter()
 world=Saved(archive,work/'partial')
 def check(k,pos,expected,kind,props=None):
  if pos in tests:assert tests[pos]['expected']==expected;return
  tests[pos]=dict(site=k,pos=pos,label=kind,expected=expected,state_properties=props or {})
 for k,r in meta.items():
  with np.load(work/(k+'.npz')) as data:
   v,n,e=extract(world,r['bounds'])
   assert np.array_equal(v,data['v']) and list(n)==list(data['names']) and len(e)==r['entities']
   a=(garage if k in drives else plan)(k,r,data,keep|set(edits)|set(tests),world)
  assert not set(edits)&set(a.plan)
  edits.update(a.plan)
  streets[k]=dict(r,stats=a.stats,records=a.records)
  for h in a.records:
   kind=h['kind'];counts[kind]+=1
   point=visit(a,h,world,edits)
   if point:
    h['visit']=point;u,g,w,_,_=point
    for j in (g,g+1):check(k,(u,j,w),'air','viewpoint')
   if pictures[kind]<2:
    pictures[kind]+=1;(overlay/'previews').mkdir(exist_ok=True)
    view(a,h,overlay/'previews'/f'Aracaju_v5.2_{kind}_{pictures[kind]}.png',r['street'])
   if kind in ('porch','threshold','frame'):
    X,Y,Z=h['at']
    for j in (Y,Y+1):
     b=world.get(X,j,Z);assert b.endswith('_door');check(k,(X,j,Z),b,'door')
   for X,Y,Z in h.get('lane',[]):
    for j in range(Y,Y+3):
     assert world.get(X,j,Z)=='air' and (X,j,Z) not in edits
     check(k,(X,j,Z),'air','clear lane')
   for p in h['positions']:
    x,y,z=p;block,props=a.plan[p]
    assert p not in keep and not (a.lock[z-a.z0,x-a.x0] or a.road[z-a.z0,x-a.x0])
    old=get(state_at(world.chunk(x//16,z//16),x,y,z),'Name').split(':')[-1]
    if kind in ('porch','threshold','frame') and y==h['at'][1]-1:
     assert old in PAVING and old!=block
     for j in (y+1,y+2):
      assert world.get(x,j,z) in ('light','air') and (x,j,z) not in edits
      check(k,(x,j,z),world.get(x,j,z),'free entrance')
    elif kind in ('porch','threshold','frame') and old!='air':
     assert h['framed'] and old in PAVING|{'white_concrete','light_gray_concrete','white_terracotta'} and old!=block
    else:assert old=='air'
    check(k,p,block,kind,props if not block.endswith('_leaves') else {})
  print(k,len(a.plan),flush=True)
 assert counts['porch'] and counts['garden'] and counts['threshold']
 assert len(edits)==sum(len(h['positions']) for r in streets.values() for h in r['records'])
 stats,retired,changed=verify_terrain(world,root,edits,{})
 assert not retired and changed==set(edits)
 name,nb=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root()
 get(nb,'Data')['LevelName']=T(8,'Aracaju 1:1 — Patios v5.2.0')
 (root/'level.dat').write_bytes(gzip.compress(encode(name,nb)))
 verified=dict(stats,**counts,changed_entity_regions=0,surveyed=50,driveways=len(drives),changed_streets=sum(bool(r["records"]) for k,r in streets.items() if k not in drives),visits=sum('visit' in h for r in streets.values() for h in r['records']),checks=len(tests))
 report=dict(verified_stats=verified,streets=streets,test_samples=list(tests.values()),signs=[],fish=[])
 put(work/'residential_validation.json',report);put(overlay/'patios52_validation.json',report)
 print('VERIFIED',verified)
if __name__=='__main__':
 (build if sys.argv[1]=='build' else prev.package)(Path(sys.argv[2]),Path(sys.argv[3]))
