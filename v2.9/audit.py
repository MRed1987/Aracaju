import sys,zipfile,collections
from pathlib import Path
sys.path.insert(0,'v2.4')
from nbt import *
z=zipfile.ZipFile(sys.argv[1]);root=Path('audit')
for n in z.namelist():
 if n.endswith(('region/r.5.3.mca','entities/r.5.3.mca')):
  p=root/Path(n).parent.name/Path(n).name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 if 'landmarks' in n.lower() and n.endswith(('.csv','.txt','.json')):
  for ln in z.read(n).decode(errors='replace').splitlines():
   if 'aruan' in ln.lower():print('LANDMARK',ln[:500])
w=World(root)
x0,x1,z0,z1=2790,2940,1590,1740
def dump(name,step,func):
 a=[[func(x,zz) for x in range(x0,x1,step)] for zz in range(z0,z1,step)]
 c=collections.Counter(i for r in a for i in r);chars=' .abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()'
 lookup={k:chars[i] if i<len(chars) else '?' for i,(k,v) in enumerate(c.most_common())}
 print(name,'legend',[(lookup[k],k,v) for k,v in c.most_common()]);print('X',x0,'step',step)
 for zz,r in zip(range(z0,z1,step),a):print(zz,''.join(lookup[i] for i in r))
dump('TOP',2,lambda x,z:w.top(x,z)[1])
dump('HEIGHT',2,lambda x,z:w.top(x,z)[0])
for y in [-1580,-1578,-1577,-1576,-1574]:
 dump('FLOOR'+str(y),2,lambda x,z:w.get(x,y,z))
groups=collections.defaultdict(list)
for cx in range(x0//16,(x1-1)//16+1):
 for cz in range(z0//16,(z1-1)//16+1):
  raw=read_region_chunk(w.region(cx,cz,'entities'),cx,cz)
  if raw:
   for e in listv(Reader(raw).root()[1],'Entities'):
    p=listv(e,'Pos')
    if len(p)==3 and x0<=p[0]<x1 and z0<=p[2]<z1:
     tags=listv(e,'Tags');groups['|'.join(tags[:2]) or get(e,'id')].append(p)
for n,p in groups.items():
 a=np.array(p);print('ENTITY',n,len(p),a.min(0).round(2).tolist(),a.max(0).round(2).tolist())
