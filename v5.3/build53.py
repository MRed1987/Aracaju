from gardens import plan,FLOOR
BASE='c9ce6f4c41ab6978cb45aed4dc6d6bd2be1dd0a40d315dd5b96ffaf22176ea61'
import rebuild as prev
from rebuild import *
from preview import iso,font,C
from PIL import Image,ImageDraw
prev.OUT='Aracaju_Jardins_v5.3.0.zip'
C.update(acacia_fence=(177,89,55),spruce_fence=(113,80,54),acacia_fence_gate=(177,89,55),spruce_fence_gate=(113,80,54),dark_oak_fence_gate=(83,55,36),poppy=(219,58,50),cornflower=(77,117,214),oxeye_daisy=(255,238,183),flowering_azalea_leaves=(119,159,85),brick_slab=(158,85,71),cut_sandstone_slab=(225,210,161))
def view(a,h,path,name):
 x,y,z=h['at'];dx,dz=h.get('normal',(1,0))
 rot={(1,0):0,(0,1):1,(-1,0):2,(0,-1):3}[dx,dz]
 im=Image.new('RGB',(1800,982),'#102e34');dr=ImageDraw.Draw(im)
 dr.text((44,26),name,font=font(39,True),fill='white')
 kind={'gate':'Portão','fence':'Cerca e portão'}[h['kind']]
 dr.text((46,88),f'{kind}   /   X {x}   Y {y}   Z {z}',font=font(24),fill='#b9d1da')
 for i in range(2):
  dr.text((44+i*890,145),['v5.2   /   Antes','v5.3   /   Depois'][i],font=font(26,True),fill='#f2e5ca')
  iso(im,(15+i*890,180,890+i*890,900),a,x-4,x+5,z-4,z+5,y-1,y+7,bool(i),rotate=rot)
 dr.text((44,920),'Projeção dos blocos salvos   /   Cores e formas aproximadas',font=font(22),fill='#b9d1da')
 im.save(path)
def build(base,work):
 assert sha(base)==BASE
 overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 archive=zipfile.ZipFile(base);meta=json.loads((work/'audit.json').read_text())
 assert len(meta)==50
 keep=set()
 for filename in ['ruas50_validation.json','coberturas51_validation.json','patios52_validation.json']:
  keep.update(tuple(t['pos']) for t in json.loads(archive.read(filename))['test_samples'])
 edits={};tests={};streets={};counts=collections.Counter();pictures=collections.Counter()
 world=Saved(archive,work/'partial')
 def check(k,pos,expected,kind,props=None):
  if pos in tests:assert tests[pos]['expected']==expected;return
  tests[pos]=dict(site=k,pos=pos,label=kind,expected=expected,state_properties=props or {})
 for k,r in meta.items():
  with np.load(work/(k+'.npz')) as data:
   v,n,e=extract(world,r['bounds'])
   assert len(e)==r['entities']
   # Reuse only the geographic masks. Block data always comes from the current save.
   current=dict(v=v,names=n,road=data['road'],lock=data['lock'],dist=data['dist'])
   a=plan(k,r,current,keep|set(edits)|set(tests),world)
  assert not set(edits)&set(a.plan)
  edits.update(a.plan)
  streets[k]=dict(r,stats=a.stats,records=a.records)
  for h in a.records:
   kind=h['kind'];counts[kind]+=1
   x,y,z=h['at'];dx,dz=h['normal']
   yaw={(1,0):90,(-1,0):-90,(0,1):180,(0,-1):0}[dx,dz]
   h['visit']=[x+2*dx,y,z+2*dz,yaw,20]
   assert a.plan[x,y,z][1]['open']=='true'
   for j in (1,2):
    assert world.get(x,y+j,z)=='air' and (x,y+j,z) not in edits
    check(k,(x,y+j,z),'air','above gate')
   if pictures[kind]<3:
    pictures[kind]+=1;(overlay/'previews').mkdir(exist_ok=True)
    view(a,h,overlay/'previews'/f'Aracaju_v5.3_{kind}_{pictures[kind]}.png',r['street'])
   for X,Y,Z in h.get('lane',[]):
    for j in range(Y,Y+3):
     assert world.get(X,j,Z)=='air' and (X,j,Z) not in edits
     check(k,(X,j,Z),'air','clear lane')
   for p in h['positions']:
    x,y,z=p;block,props=a.plan[p]
    assert p not in keep and not (a.lock[z-a.z0,x-a.x0] or a.road[z-a.z0,x-a.x0])
    old=get(state_at(world.chunk(x//16,z//16),x,y,z),'Name').split(':')[-1]
    assert old=='air'
    check(k,p,block,kind,props if not block.endswith('_leaves') else {})
  print(k,len(a.plan),flush=True)
 assert counts['gate'] and counts['fence']
 assert len(edits)==sum(len(h['positions']) for r in streets.values() for h in r['records'])
 stats,retired,changed=verify_terrain(world,root,edits,{})
 assert not retired and changed==set(edits)
 name,nb=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root()
 get(nb,'Data')['LevelName']=T(8,'Aracaju 1:1 — Jardins v5.3.0')
 (root/'level.dat').write_bytes(gzip.compress(encode(name,nb)))
 verified=dict(stats,**counts,changed_entity_regions=0,surveyed=50,changed_streets=sum(bool(r["records"]) for k,r in streets.items()),visits=sum('visit' in h for r in streets.values() for h in r['records']),checks=len(tests))
 report=dict(verified_stats=verified,streets=streets,test_samples=list(tests.values()),signs=[],fish=[])
 put(work/'residential_validation.json',report);put(overlay/'jardins53_validation.json',report)
 print('VERIFIED',verified)
if __name__=='__main__':
 (build if sys.argv[1]=='build' else prev.package)(Path(sys.argv[2]),Path(sys.argv[3]))
