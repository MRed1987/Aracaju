"""Find closed, empty rooms from double-height doors without OSM footprints."""
import sys,json,collections
from pathlib import Path
import numpy as np
from scipy.ndimage import label,binary_dilation,binary_erosion
sys.path.insert(0,'v4.6')
from design import FLOOR,AIR,DIRS
def survey(k,r,d,margin=32):
 x0,x1,z0,z1,y0,y1=r['bounds']
 v=d['v'];n=list(map(str,d['names']));lock=d['lock']
 door=np.array([b.endswith('_door') and b!='iron_door' for b in n])
 glass=np.array(['glass' in b for b in n])
 air=np.array([b in AIR for b in n])
 floor=np.array([b in FLOOR|{'mud_bricks','light_gray_concrete_powder'} for b in n])
 wall=np.array([b in FLOOR or 'glass' in b or b.endswith(('_concrete','_terracotta','_bricks','_planks','_sandstone','_stone','_log')) for b in n])
 furn=np.array([b.endswith(('_carpet','_bed','_fence','_stairs','_slab','_wool','_trapdoor')) or b in ('barrel','lantern','bookshelf','ladder','cauldron','chest','crafting_table','furnace','flower_pot') for b in n])
 hits=door[v];counts=collections.Counter();records=[]
 for i,z,x in np.argwhere(hits[:-1]&hits[1:]).tolist():
  if not (margin<=x<x1-x0-margin and margin<=z<z1-z0-margin and 1<=i<len(v)-10):continue
  counts['doors']+=1
  if lock[z,x]:counts['excluded_zone']+=1;continue
  a,b=max(0,z-31),max(0,x-31)
  t=v[i-1:i+10,a:z+32,b:x+32];Z,X=z-a,x-b
  if not floor[t[0,Z,X]]:counts['threshold']+=1;continue
  open2=air[t[1]]&air[t[2]]
  covered=wall[t[3:]].any(axis=0)
  outer=open2&floor[t[0]]&~covered
  ol,_=label(outer)
  if not any(ol[Z+dz,X+dx] and (ol==ol[Z+dz,X+dx]).sum()>=6 for dx,dz in DIRS):
   counts['outside']+=1;continue
  cc,_=label(open2)
  options=[]
  reason='no_enclosure'
  for cid in set(cc[Z+dz,X+dx] for dx,dz in DIRS)-{0}:
   room=cc==cid
   if room.sum()<22 or room.sum()>320 or room[[0,-1]].any() or room[:,[0,-1]].any():continue
   edge=binary_dilation(room)&~room
   if np.any(lock[a:z+32,b:x+32]&(edge|room)):reason='protected';continue
   if (hits[i,a:z+32,b:x+32]&edge).sum()!=1:reason='multiple_doors';continue
   if not floor[t[0]][room].all() or not covered[room].all():reason='floor_or_roof';continue
   if furn[t[1:3]][:,edge].any():reason='existing_fixtures';continue
   side=wall[t[1]]|wall[t[2]]
   if not (side|door[t[1]])[edge].all() or not (glass[t[1:3]][:,edge]).any():reason='walls';continue
   zz,xx=np.where(room)
   if max(np.ptp(xx),np.ptp(zz))>28:reason='size';continue
   options.append(dict(tile=k,entry=[x+x0,i+y0,z+z0],cells=[[u+b+x0,w+a+z0] for w,u in zip(zz.tolist(),xx.tolist())],area=int(room.sum())))
  if len(options)==1:records+=options;counts['accepted']+=1
  else:counts[reason if not options else 'ambiguous']+=1
 return counts,records
if __name__=='__main__':
 p=Path(sys.argv[1]);meta=json.loads((p/'audit.json').read_text());tot=collections.Counter();rs=[]
 for k,r in meta.items():
  with np.load(p/(k+'.npz')) as d:
   co,ls=survey(k,r,d,8 if 'records' in r else 32)
  tot.update(co);rs+=ls
 print(tot,len(rs),sum(r['area'] for r in rs))
 Path('detected.json').write_text(json.dumps(rs))
