from rooms import fit
import rebuild as previous
from rebuild import *
from design import LABELS
from preview import iso,frame
BASE_SHA='60577dac41de8ee5ce41fc5f577e0f6eb181469a0cdbbcaf9cca5bc382d44863'
previous.OUT='Aracaju_Casas_v4.8.0.zip'
def compare(a,path):
 h=a.houses[0];LABELS[a.key]='OSM '+a.key
 im,d=frame(a,'Ground-floor cutaway from saved blocks | v4.6 to v4.8')
 x,z,u,v=h['bounds'];y=h['floor']
 from preview import font
 d.rectangle((0,0,1800,65),fill='#1b3035');d.text((30,18),'Aracaju  ·  Casas v4.8  /  OSM '+a.key,font=font(36,True),fill='white')
 for i in range(2):
  d.text((30+i*890,108),('Before' if not i else 'After'),font=font(25,True),fill='#f2e5ca')
  iso(im,(15+i*890,150,890+i*890,940),a,math.floor(x)-1,math.ceil(u)+1,math.floor(z)-1,math.ceil(v)+1,y,y+3,bool(i),rotate=1)
 im.save(path)
def make(base,work):
 assert sha(base)==BASE_SHA;overlay=work/'overlay';root=overlay/PREFIX;root.mkdir(parents=True,exist_ok=True)
 z=zipfile.ZipFile(base);world=Saved(z,work/'partial');audit=json.loads((work/'audit.json').read_text())
 areas={};plan={};beds={};report={};totals=collections.Counter();selected=[];allchecks=[]
 for k,r in audit.items():
  data=np.load(work/(k+'.npz'));v,n,e=extract(world,r['bounds'])
  assert np.array_equal(v,data['v']) and list(n)==list(data['names']),k
  assert e==json.loads((work/(k+'_entities.json')).read_text()),k
  a=fit(k,r,data,e,world);areas[k]=a
  for x,y,z0 in a.plan:
   Z,X=z0-a.z0,x-a.x0
   assert int(a.owner[Z,X])>0 and not (a.lock[Z,X] or a.road[Z,X] or a.public[Z,X]) and a.traffic[Z,X]>5.2
  assert not set(plan)&set(a.plan);plan.update(a.plan);beds.update(a.beds)
  counts=collections.Counter(g['kind'] for h in a.houses for g in h['groups'])
  totals.update(counts)
  totals.update({'matched_enhanced_buildings':len(a.houses),'mapped_candidates_audited':len(r['records']),'furnished_buildings':sum(bool(h['groups']) for h in a.houses),'new_furniture_groups':sum(counts.values()),'native_facade_material_swaps':sum(h['facade_blocks'] for h in a.houses),'furnished_floors':sum(f['groups']>0 for h in a.houses for f in h['floor_reports']),'new_native_exterior_doors':sum(bool(h['new_native_door']) for h in a.houses),'new_bed_blocks':len(a.beds),'prior_entity_anchors_in_audits_preserved':len(e)})
  report[k]={'finding':a.finding,'houses':a.houses,'count_by_kind':dict(counts),'rejections':dict(a.rejections),'mapped_candidates':len(r['records']),'existing_entity_anchors':len(e)}
  (overlay/'previews').mkdir(parents=True,exist_ok=True)
  if a.houses and k in ('848516306','848516324','847199543'):
   compare(a,overlay/'previews'/f'Aracaju_v4.8_{k}_detail.png')
  for p,(b,props) in a.plan.items():
   assert get(state_at(world.chunk(p[0]//16,p[2]//16),*p),'Name') in ('minecraft:air','minecraft:cave_air','minecraft:void_air')
   sample=dict(site=k,building=int(k),pos=list(p),expected=b,label='fixture')
   if p in a.beds:sample.update(bed_part=a.beds[p],state_properties=props)
   selected.append(sample)
  for sample in a.samples:
   if sample['label'] in ('clear floor approach','existing entry'):
    x,y,b=sample['pos']
    sample['expected']=get(state_at(world.chunk(x//16,b//16),x,y,b),'Name').split(':')[-1]
    selected.append(sample)
  print(k,a.finding,len(a.plan),flush=True)
 assert len(areas)==18 and totals['furnished_buildings']==10 and len(beds)==20
 # Each bed consists of two neighboring, supported correctly oriented parts.
 for p,part in beds.items():
  x,y,z0=p;b,props=plan[p];dx,dz={'north':(0,-1),'south':(0,1),'east':(1,0),'west':(-1,0)}[props['facing']];q=(x+dx,y,z0+dz) if part=='foot' else (x-dx,y,z0-dz)
  assert beds[q]!=part and plan[q][0]==b and plan[q][1]['facing']==props['facing']
 stats,archives,changed=verify_terrain(world,root,plan,beds)
 assert not archives and set(beds)<=changed
 n,d=Reader(gzip.decompress(z.read(PREFIX+'level.dat'))).root();get(d,'Data')['LevelName']=T(8,'Aracaju 1:1 — Casas v4.8.0');(root/'level.dat').write_bytes(gzip.compress(encode(n,d)))
 totals['functional_bed_pairs']=len(beds)//2
 verified={**stats,**dict(totals),'new_bed_block_entities':len(beds),'existing_block_entities_retired':0,'changed_entity_regions':0,'audited_footprints':len(areas)}
 report={'verified_stats':verified,'areas':report,'test_samples':selected,'all_planned_fixture_checks':len(selected),'signs':[],'fish':[],'source':json.loads((work/'residential_source.json').read_text()),'limitations':['OSM residential footprints from the v4.7 review. Ground-floor layouts are original approximations. No changes to facades or upper stories. Previews are offline block projections.']}
 put(work/'residential_validation.json',report);put(overlay/'residential48_validation.json',report)
 print('RESIDENTIAL VERIFIED',json.dumps(verified),flush=True)
if __name__=='__main__':
 op=sys.argv[1];b=Path(sys.argv[2]);w=Path(sys.argv[3]);(make if op=='build' else package)(b,w)

