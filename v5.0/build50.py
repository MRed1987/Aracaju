from frontage import plan,FLOWERS
from streets import BASE
import rebuild as prev
from rebuild import *
from design import FLOOR,NEUTRAL
from preview import iso,font,C
from PIL import Image,ImageDraw
prev.OUT='Aracaju_Ruas_v5.0.0.zip'
C.update(smooth_sandstone=(228,209,161),smooth_quartz=(243,239,231),polished_diorite=(184,183,181),yellow_terracotta=(188,128,35),cyan_terracotta=(86,92,92),light_blue_terracotta=(113,108,137))
def view(a,h,path,name):
 x,y,z=h['at'];dx,dz=h['normal'];L=h['length']
 im=Image.new('RGB',(1800,1020),'#142f35');dr=ImageDraw.Draw(im)
 dr.text((44,26),name,font=font(39,True),fill='white')
 dr.text((46,88),f'ARACAJU   /   X {x}   Y {y}   Z {z}      ·      Fachada em blocos',font=font(22),fill='#b9d1da')
 from preview import color
 size=min(96,821//(L+4))
 for i in range(2):
  left=42+i*890
  dr.text((left,158),['v4.9   /   Antes','v5.0   /   Depois'][i],font=font(26,True),fill='#f2e5ca')
  for j in range(-2,L+2):
   for t in range(-1,6):
    p=x+abs(dz)*j,y+t,z+abs(dx)*j
    block=(a.now if i else a.get)(*p)
    u=left+((j+2) if dz-dx>0 else (L+1-j))*size;v=912-(t+2)*size
    if block in AIR:continue
    c=color(block)
    if 'glass' in block:c=(91,150,166)
    if block.endswith('_door'):c=(126,85,54)
    dr.rectangle((u,v,u+size-2,v+size-2),fill=c)
    dr.line((u,v,u+size-2,v),fill=tuple(min(255,b+19) for b in c),width=2)
    if 'glass' in block:
     dr.line((u+size//4,v+size//2,u+size//2,v+size//4),fill='#c0e0df',width=3)
    if i and p in a.plan:dr.rectangle((u+3,v+3,u+size-5,v+size-5),outline='#ffdd83',width=2)
 dr.text((44,951),'Contorno dourado = bloco alterado.   Cores aproximadas.   Projeção frontal da parede, sem objetos à frente.',font=font(22),fill='#f2e5ca')
 im.save(path)
def viewpoint(a,h,world):
 x,y,z=h['at'];dx,dz=h['normal']
 for i in range(6,1,-1):
  u=x+i*dx+abs(dz)*(h['length']//2);w=z+i*dz+abs(dx)*(h['length']//2)
  if a.lock[w-a.z0,u-a.x0] or a.road[w-a.z0,u-a.x0]:continue
  if (u,y,w) in a.plan or world.get(u,y-1,w) not in FLOOR:continue
  if all(world.get(u,j,w)=='air' for j in (y,y+1)) and all(world.get(u-dx*q,y+1,w-dz*q)=='air' for q in range(i)):
   yaw={(1,0):90,(-1,0):-90,(0,1):180,(0,-1):0}[dx,dz]
   return [u,y,w,yaw]
def build(base,work):
 assert sha(base)==BASE
 overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 archive=zipfile.ZipFile(base);meta=json.loads((work/'audit.json').read_text())
 assert len(meta)==50
 edits={};tests=[];streets={};counts=collections.Counter();pictures=0
 world=Saved(archive,work/'partial')
 for k,r in meta.items():
  with np.load(work/(k+'.npz')) as data:
   v,n,e=extract(world,r['bounds'])
   assert np.array_equal(v,data['v']) and list(n)==list(data['names']) and len(e)==r['entities']
   a=plan(k,r,data,world)
  assert not set(edits)&set(a.plan)
  edits.update(a.plan)
  info=dict(r,stats=a.stats,records=a.records)
  streets[k]=info
  for h in a.records:
   counts[h['kind']]+=1;counts[h['kind']+'_blocks']+=h['blocks']
  fronts=sorted([h for h in a.records if h['kind']=='facade'],key=lambda h:-h['blocks'])
  for h in fronts:
   point=viewpoint(a,h,world)
   if not point:continue
   info['visit']=point
   u,y,w,yaw=point
   for j in (y,y+1):tests.append(dict(site=k,pos=[u,j,w],expected='air',label='viewpoint'))
   if h['blocks']>=12 and pictures<5:
    pictures+=1;(overlay/'previews').mkdir(exist_ok=True)
    view(a,h,overlay/'previews'/f'Aracaju_v5.0_{k}_front.png',r['street'])
   break
  for pos,(block,_) in a.plan.items():
   x,y,z=pos
   old=get(state_at(world.chunk(x//16,z//16),x,y,z),'Name').split(':')[-1]
   if block in sum(FLOWERS,()):
    assert old=='air' and world.get(x,y-1,z) in ('grass_block','dirt')
    kind='flower'
   else:
    assert old in NEUTRAL|{'stone_bricks'} and old!=block
    kind='facade'
   tests.append(dict(site=k,pos=pos,label=kind,expected=block))
  print(k,r['street'],len(a.plan),info.get('visit'),flush=True)
 assert pictures and counts['facade'] and counts['flowers']
 assert all(tuple(t['pos']) not in edits for t in tests if t['label']=='viewpoint')
 stats,retired,changed=verify_terrain(world,root,edits,{})
 assert not retired and changed==set(edits)
 name,nb=Reader(gzip.decompress(archive.read(PREFIX+'level.dat'))).root()
 get(nb,'Data')['LevelName']=T(8,'Aracaju 1:1 — Ruas v5.0.0')
 (root/'level.dat').write_bytes(gzip.compress(encode(name,nb)))
 verified=dict(stats,**counts,changed_entity_regions=0,surveyed=len(meta),changed_streets=sum(bool(r['records']) for r in streets.values()),visits=sum('visit' in r for r in streets.values()),checks=len(tests))
 report=dict(verified_stats=verified,streets=streets,test_samples=tests,signs=[],fish=[])
 put(work/'residential_validation.json',report);put(overlay/'ruas50_validation.json',report)
 print('VERIFIED',verified)
if __name__=='__main__':
 (build if sys.argv[1]=='build' else prev.package)(Path(sys.argv[2]),Path(sys.argv[3]))
