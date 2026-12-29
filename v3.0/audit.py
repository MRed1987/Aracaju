import sys,zipfile,json,os,gzip
from pathlib import Path
sys.path.insert(0,'v2.4')
from nbt import Reader,get,T
z=zipfile.ZipFile(sys.argv[1])
print('All metadata-like entries')
for n in z.namelist():
 if n.endswith('/'):continue
 tail=n.rsplit('/',1)[-1].lower()
 if ('arnis' in n.lower() and ('metadata' in n.lower() or tail.endswith('.json') and '/data/' not in n.lower())) or (n.count('/')<=2 and tail.endswith(('.txt','.json','.csv','.md','.dat','.geojson','.toml','.yml'))):
  print(n, z.getinfo(n).file_size)
  if z.getinfo(n).file_size<100000 and not tail.endswith('.dat'):
   if 'validation' not in tail and 'notes' not in tail and 'audit' not in tail and 'test' not in tail:
    print(z.read(n).decode(errors='replace')[:12000])
p='saves/Aracaju Ultimate/level.dat';name,d=Reader(gzip.decompress(z.read(p))).root();D=get(d,'Data')
print('LEVEL_KEYS',list(D))
for k,v in D.items():
 if 'arnis' in k.lower() or 'spawn' in k.lower():print(k,v)
print('REGION BOUNDS')
rs=[tuple(map(int,n.rsplit('/',1)[-1].split('.')[1:3])) for n in z.namelist() if n.startswith('saves/Aracaju Ultimate/region/') and n.endswith('.mca')]
print(len(rs),min(x for x,z in rs),max(x for x,z in rs),min(z for x,z in rs),max(z for x,z in rs))
