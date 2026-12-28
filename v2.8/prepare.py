"""Extract only terrain; protect unique detailed sites and every entity-bearing chunk."""
from pathlib import Path
import zipfile, shutil, struct, re, hashlib, sys, json
BASE_SHA='4409080e05fe734853e6aea08fdaf8c64ec0785ebcb17de2ab9a3c02342bcbc1'
PREFIX='saves/Aracaju Ultimate/'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main(base,work):
 work=Path(work);src=work/'source';src.mkdir(parents=True,exist_ok=True)
 assert sha(base)==BASE_SHA,'Wrong original archive'
 protected={tuple(map(int,l.split())) for l in (Path(__file__).parent.parent/'v2.4/protected_chunks.txt').read_text().splitlines() if l.strip()}
 prior=len(protected);entity_chunks=set()
 with zipfile.ZipFile(base) as z:
  rs=[n for n in z.namelist() if n.startswith(PREFIX+'region/') and n.endswith('.mca')];assert len(rs)==1432,len(rs)
  for n in z.namelist():
   if n.startswith(PREFIX+'entities/') and n.endswith('.mca'):
    m=re.fullmatch(r'r\.(-?\d+)\.(-?\d+)\.mca',Path(n).name);assert m,n
    rx,rz=map(int,m.groups())
    with z.open(n) as f:h=f.read(4096)
    assert len(h)==4096,n
    for i,loc in enumerate(struct.unpack('>1024I',h)):
     if loc:entity_chunks.add((rx*32+i%32,rz*32+i//32))
  # Preserve earlier hand-built details and existing displays/traffic/merchants.
  # A chunk with an entity stream may contain an empty list; conservative is safe.
  protected|=entity_chunks
  for i,name in enumerate(rs):
   with z.open(name) as a,(src/Path(name).name).open('wb') as b:shutil.copyfileobj(a,b,1024*1024)
   if (i+1)%200==0:print('Extracted',i+1,'/',len(rs),flush=True)
 (work/'protected_chunks.txt').write_text(''.join(f'{x} {z}\n' for x,z in sorted(protected)))
 p={'base_sha256':BASE_SHA,'terrain_regions':len(rs),'prior_protected_coordinates':prior,'entity_chunk_coordinates':len(entity_chunks),'total_protected_coordinates':len(protected)}
 (work/'protection.json').write_text(json.dumps(p,indent=2));print(p,flush=True)
if __name__=='__main__':main(*sys.argv[1:])
