from layout import *
from survey import BASE
import rebuild as prev
from rebuild import *
from preview import iso,frame,font
from design import LABELS
prev.OUT='Aracaju_Espacos_v4.9.0.zip'
def compare(a,h,path):
 LABELS[a.key]='Espaços'
 im,d=frame(a,'Ground-floor cutaway from saved blocks  /  v4.8 and v4.9')
 x,z,u,v=h['bounds'];y=h['floor']
 d.rectangle((0,0,1800,65),fill='#1b3035')
 d.text((30,18),f'Aracaju  ·  Espaços v4.9  /  {h["entry"]}',font=font(36,True),fill='white')
 for i in range(2):
  d.text((30+i*890,108),'After' if i else 'Before',font=font(25,True),fill='#f2e5ca')
  iso(im,(15+i*890,150,890+i*890,940),a,x-1,u+1,z-1,v+1,y,y+3,bool(i),rotate=1)
 im.save(path)
def build(base,work):
 assert sha(base)==BASE
 overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 archive=zipfile.ZipFile(base);meta=json.loads((work/'audit.json').read_text())
 assert len(meta)==100
 plan={};tests=[];rooms=[];counts=collections.Counter();furn=collections.Counter();pictures=0
 world=Saved(archive,work/'partial')
 for k,r in meta.items():
  with np.load(work/(k+'.npz')) as data:
   co,ls=survey(k,r,data);counts.update(co)
   if not ls:continue
   v,n,e=extract(world,r['bounds'])
   assert np.array_equal(v,data['v']) and list(n)==list(data['names']) and len(e)==r['entities']
   a=make_tile(k,r,data)
  for h in ls:
   additions=arrange(a,h,world)
   del h['cells'];rooms.append(h)
   if not additions:continue
   assert not set(plan)&set(additions)
   plan.update(additions)
   def check(pos,label,block):
    tests.append(dict(site=k,pos=pos,label=label,expected=block))
   for pos,(block,_) in additions.items():
    x,y,z=pos
    assert not a.lock[z-a.z0,x-a.x0]
    assert get(state_at(world.chunk(x//16,z//16),x,y,z),'Name') in ('minecraft:air','minecraft:cave_air','minecraft:void_air')
    check(pos,'fixture',block)
   x,y,z=h['entry'];check(h['entry'],'entry',world.get(x,y,z))
   for group in h['groups']:
    furn[group['kind']]+=1
    u,w=group['approach']
    assert (u,y,w) not in plan
    check((u,y,w),'approach',world.get(u,y,w))
   if pictures<3 and len(h['groups'])==4 and 110<=h['area']<=165:
    pictures+=1;(overlay/'previews').mkdir(exist_ok=True)
    compare(a,h,overlay/'previews'/f'Aracaju_v4.9_{pictures}_detail.png')
  print(k,len(ls),len(plan),flush=True)
 assert counts['doors']==4122 and len(rooms)==152 and plan and pictures
 assert all(tuple(t['pos']) not in plan for t in tests if t['label']!='fixture')
 stats,retired,changed=verify_terrain(world,root,plan,{})
 assert not retired and changed==set(plan)
 name,nb=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root()
 get(nb,'Data')['LevelName']=T(8,'Aracaju 1:1 — Espaços v4.9.0')
 (root/'level.dat').write_bytes(gzip.compress(encode(name,nb)))
 verified=dict(stats,**furn,changed_entity_regions=0,tiles=100,doors=counts['doors'],enclosed_rooms=len(rooms),furnished_rooms=sum(bool(h['groups']) for h in rooms),groups=sum(furn.values()),checks=len(tests))
 report=dict(verified_stats=verified,detection=counts,rooms=rooms,test_samples=tests,signs=[],fish=[])
 put(work/'residential_validation.json',report);put(overlay/'spaces49_validation.json',report)
 print('VERIFIED',verified)
if __name__=='__main__':
 (build if sys.argv[1]=='build' else prev.package)(Path(sys.argv[2]),Path(sys.argv[3]))
