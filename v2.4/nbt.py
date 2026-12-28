import struct,zlib,gzip,math,time,io,os,collections,hashlib
from pathlib import Path
import numpy as np
from functools import lru_cache
@lru_cache(maxsize=2048)
def cached_state(b,props):
 d=state(b,dict(props));return d,val(10,d)
class Reader:
 def __init__(self,b): self.f=io.BytesIO(b)
 def read(self,n):
  b=self.f.read(n)
  if len(b)!=n: raise EOFError((n,len(b)))
  return b
 def num(self,fmt): return struct.unpack('>'+fmt,self.read(struct.calcsize(fmt)))[0]
 def string(self):return self.read(self.num('H')).decode('utf8',errors='surrogateescape')
 def value(self,t):
  if t in (1,2,3,4,5,6):return self.num({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[t])
  if t==7:return self.read(self.num('i'))
  if t==8:return self.string()
  if t==9:
   k=self.num('B');n=self.num('i');return k,[self.value(k) for _ in range(n)]
  if t==10:
   d={}
   while (k:=self.num('B'))!=0:
    n=self.string();d[n]=(k,self.value(k))
   return d
  if t in (11,12):return self.read(self.num('i')*(4 if t==11 else 8))
  raise ValueError(t)
 def root(self):
  assert self.num('B')==10
  return self.string(),self.value(10)
def s(s):
 b=s.encode('utf8',errors='surrogateescape');return struct.pack('>H',len(b))+b
def val(t,v):
 if t in (1,2,3,4,5,6):return struct.pack('>'+{1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[t],v)
 if t in (7,11,12):return struct.pack('>i',len(v)//{7:1,11:4,12:8}[t])+v
 if t==8:return s(v)
 if t==9:
  k,ls=v;return bytes([k])+struct.pack('>i',len(ls))+b''.join(val(k,x) for x in ls)
 if t==10:return b''.join(bytes([k])+s(n)+val(k,x) for n,(k,x) in v.items())+bytes(1)
 raise ValueError(t)
def encode(n,d):return b'\x0a'+s(n)+val(10,d)
def get(d,k,default=None):return d.get(k,(0,default))[1]
def listv(d,k):return get(d,k,(0,[]))[1]
def T(t,v):return t,v
def state(n,props=None):
 d={'Name':T(8,'minecraft:'+n if ':'not in n else n)}
 if props:d['Properties']=T(10,{k:T(8,str(v)) for k,v in props.items()})
 return d
def read_region_chunk(path,cx,cz):
 if not path.exists():return None
 with path.open('rb') as f:
  f.seek(4*(cx%32+32*(cz%32)));loc=struct.unpack('>I',f.read(4))[0]
  if not loc:return None
  f.seek((loc>>8)*4096);n=struct.unpack('>I',f.read(4))[0];method=f.read(1)[0];payload=f.read(n-1)
  if method==1:return gzip.decompress(payload)
  if method==2:return zlib.decompress(payload)
  if method==3:return payload
  raise ValueError(method)
def rewrite_region(path,updates,dest):
 old=path.read_bytes() if path.exists() else bytes(8192);header=bytearray(old[:8192]);new=bytearray(header)
 for i in range(1024):
  if i in updates:
   packed=zlib.compress(updates[i],6);stream=struct.pack('>I',len(packed)+1)+b'\x02'+packed
   header[4096+4*i:4100+4*i]=struct.pack('>I',int(time.time()))
  else:
   loc=struct.unpack_from('>I',old,4*i)[0]
   if not loc:continue
   off=(loc>>8)*4096;n=struct.unpack_from('>I',old,off)[0];stream=old[off:off+4+n]
  sectors=(len(stream)+4095)//4096
  assert sectors<256
  struct.pack_into('>I',header,4*i,(len(new)//4096<<8)|sectors);new.extend(stream);new.extend(bytes(sectors*4096-len(stream)))
 new[:8192]=header;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(new)
def unpack_longs(raw,bits,n):
 arr=np.frombuffer(raw,dtype='>u8').astype(np.uint64);p=64//bits;i=np.arange(n,dtype=np.uint64)
 return ((arr[i//p]>>((i%p)*bits))&((1<<bits)-1)).astype(np.int32)
def pack_longs(vals,bits):
 p=64//bits;v=np.asarray(vals,dtype=np.uint64).ravel();n=(len(v)+p-1)//p;padded=np.zeros(n*p,dtype=np.uint64);padded[:len(v)]=v
 a=(padded.reshape(n,p)<<(np.arange(p,dtype=np.uint64)*bits)).sum(axis=1,dtype=np.uint64);return a.astype('>u8').tobytes()
AIR={'air','cave_air','void_air','light'}
class Section:
 def __init__(self,d):
  self.d=d;self.sy=get(d,'Y');self.bs=get(d,'block_states',{'palette':T(9,(10,[state('air')]))});self.palette=listv(self.bs,'palette');self.names=[get(v,'Name').split(':',1)[-1] for v in self.palette];self.a=None;self.map={val(10,v):i for i,v in enumerate(self.palette)};self.changed=False
 def decode(self):
  if self.a is None:
   raw=get(self.bs,'data')
   self.a=(unpack_longs(raw,max(4,(len(self.palette)-1).bit_length()),4096) if raw else np.zeros(4096,dtype=np.int32)).reshape(16,16,16)
  return self.a
 def get(self,x,y,z):return self.names[self.decode()[y%16,z%16,x%16]]
 def set(self,x,y,z,b,props=None):
  a=self.decode();pal,k=cached_state(b,tuple((props or {}).items()))
  if k not in self.map:self.map[k]=len(self.palette);self.palette.append(pal);self.names.append(b)
  i=self.map[k]
  if a[y%16,z%16,x%16]==i:return False
  a[y%16,z%16,x%16]=i;self.changed=True;return True
 def save(self):
  if not self.changed:return
  self.bs['palette']=T(9,(10,self.palette))
  if len(self.palette)>1:self.bs['data']=T(12,pack_longs(self.a,max(4,(len(self.palette)-1).bit_length())))
  else:self.bs.pop('data',None)
  self.d['block_states']=T(10,self.bs)
  for k in ('BlockLight','SkyLight'):self.d.pop(k,None)
class Chunk:
 def __init__(self,raw):
  self.raw=raw;self.name,self.d=Reader(raw).root();self.sections={get(d,'Y'):Section(d) for d in listv(self.d,'sections') if get(d,'block_states')};self.changed=set();self.edits=0
 def get(self,x,y,z):
  a=self.sections.get(y//16)
  return a.get(x,y,z) if a else 'air'
 def set(self,x,y,z,b,props=None):
  sy=y//16
  if sy not in self.sections:
   if b=='air':return
   if not -127<=sy<=127:raise ValueError(sy)
   d={'Y':T(1,sy),'block_states':T(10,{'palette':T(9,(10,[state('air')]))}),'biomes':T(10,{'palette':T(9,(8,['minecraft:plains']))})};listv(self.d,'sections').append(d);self.sections[sy]=Section(d)
  if self.sections[sy].set(x,y,z,b,props):self.changed.add((x%16,z%16));self.edits+=1
 def top(self,x,z,ignore=()):
  for sy,sec in sorted(self.sections.items(),reverse=True):
   if all(n in AIR or n in ignore for n in sec.names):continue
   col=sec.decode()[:,z%16,x%16]
   for y in range(15,-1,-1):
    b=sec.names[col[y]]
    if b not in AIR and b not in ignore:return sy*16+y,b
  return -2033,'air'
 def save(self):
  if not self.changed:return self.raw
  for s in self.sections.values():s.save()
  self.d['isLightOn']=T(1,0)
  hs=get(self.d,'Heightmaps',{})
  for k,(t,raw) in hs.items():
   bits=12 if len(raw)==416 else next((b for b in range(9,14) if len(raw)==8*math.ceil(256/(64//b))),None)
   if bits is None:continue
   a=unpack_longs(raw,bits,256)
   ignore=set()
   if k=='OCEAN_FLOOR':ignore={'water','lava','kelp','kelp_plant','seagrass','tall_seagrass'}
   elif k=='MOTION_BLOCKING_NO_LEAVES':ignore={n for sec in self.sections.values() for n in sec.names if n.endswith('_leaves')}
   for x,z in self.changed:a[z*16+x]=max(0,self.top(x,z,ignore)[0]+1+2032)
   hs[k]=T(12,pack_longs(a,bits))
  return encode(self.name,self.d)
class World:
 def __init__(self,root):self.root=Path(root);self.chunks={};self.entities=collections.defaultdict(list)
 def region(self,cx,cz,kind='region'):return self.root/kind/f'r.{cx//32}.{cz//32}.mca'
 def chunk(self,cx,cz):
  k=(cx,cz)
  if k not in self.chunks:
   raw=read_region_chunk(self.region(*k),*k)
   if raw is None:raise ValueError(f'No chunk {k}')
   self.chunks[k]=Chunk(raw)
  return self.chunks[k]
 def get(self,x,y,z):return self.chunk(x//16,z//16).get(x,y,z)
 def top(self,x,z):return self.chunk(x//16,z//16).top(x,z)
 def set(self,x,y,z,b,props=None):self.chunk(x//16,z//16).set(x,y,z,b,props)
 def add_entity(self,x,z,e):self.entities[(math.floor(x/16),math.floor(z/16))].append(e)
 def changes(self):
  for (cx,cz),c in self.chunks.items():
   if c.changed:yield 'region',cx,cz,c.raw,c.save()
  for (cx,cz),es in self.entities.items():
   old=read_region_chunk(self.region(cx,cz,'entities'),cx,cz)
   if old:n,d=Reader(old).root()
   else:n='';d={'DataVersion':T(3,4189),'Position':T(11,struct.pack('>ii',cx,cz)),'Entities':T(9,(10,[]))}
   listv(d,'Entities').extend(es);yield 'entities',cx,cz,old,encode(n,d)
 def write(self,stage):
  stage=Path(stage);groups=collections.defaultdict(dict);records=list(self.changes())
  for kind,cx,cz,old,new in records:
   Reader(new).root();groups[(kind,cx//32,cz//32)][cx%32+32*(cz%32)]=new
  for (kind,rx,rz),up in groups.items():
   p=self.root/kind/f'r.{rx}.{rz}.mca';q=stage/kind/p.name;rewrite_region(p,up,q)
   for i,new in up.items():assert read_region_chunk(q,rx*32+i%32,rz*32+i//32)==new
   p.parent.mkdir(parents=True,exist_ok=True);os.replace(q,p)
  return records


