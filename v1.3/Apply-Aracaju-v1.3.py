"""Install the Aracaju v1.3 city polish on a fresh v1.2 Java world.
Python 3.9+ only; close Minecraft. Source chunks are validated before writes.
"""
import argparse,hashlib,json,zipfile,struct,gzip,zlib,shutil,time
from pathlib import Path
from collections import defaultdict
def digest(b):return hashlib.sha256(b).hexdigest() if b is not None else None
def read_chunk(path,index):
    if not path.exists():return None
    with path.open('rb') as f:
        f.seek(index*4);loc=int.from_bytes(f.read(4),'big')
        if not loc:return None
        f.seek((loc>>8)*4096);ln=int.from_bytes(f.read(4),'big');method=f.read(1)[0];payload=f.read(ln-1)
        if method==2:return zlib.decompress(payload)
        if method==1:return gzip.decompress(payload)
        if method==3:return payload
        raise ValueError(f'Unsupported compression: {method}')
def rewrite_region(path,updates,dest):
    old=path.read_bytes() if path.exists() else bytes(8192)
    if len(old)<8192:raise ValueError('Invalid region')
    header=bytearray(old[:8192]);new=bytearray(header)
    for i in range(1024):
        loc=int.from_bytes(old[4*i:4*i+4],'big')
        if i not in updates and not loc:continue
        if i in updates:
            packed=zlib.compress(updates[i],6)
            stream=struct.pack('>I',len(packed)+1)+b'\x02'+packed
            header[4096+4*i:4100+4*i]=struct.pack('>I',int(time.time()))
        else:
            off=(loc>>8)*4096;size=int.from_bytes(old[off:off+4],'big');stream=old[off:off+4+size]
        n=(len(stream)+4095)//4096
        if n>255:raise ValueError('Chunk larger than Anvil region sector limit')
        header[4*i:4*i+4]=struct.pack('>I',(len(new)//4096<<8)|n)
        new+=stream+bytes(n*4096-len(stream))
    new[:8192]=header
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(new)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('world',help='Path to an extracted fresh Aracaju v1.2 save')
    parser.add_argument('--check',action='store_true',help='Validate without changing files')
    args=parser.parse_args();world=Path(args.world).resolve()
    if not (world/'level.dat').is_file() or not (world/'arnis_one_world.json').is_file():raise SystemExit('Not an extracted Aracaju world')
    updates=defaultdict(dict)
    with zipfile.ZipFile(Path(__file__).with_name('city_polish_chunks.zip')) as z:
        records=json.loads(z.read('manifest.json'))
        for e in records:
            kind,cx,cz=e['kind'],e['cx'],e['cz'];rel=Path(kind)/f'r.{cx//32}.{cz//32}.mca';i=cx%32+32*(cz%32)
            before=digest(read_chunk(world/rel,i));raw=z.read(e['file'])
            if digest(raw)!=e['after']:raise SystemExit('Corrupt patch')
            if before==e['after']:continue
            if before!=e['before']:raise SystemExit(f'Changed chunk {kind}:{cx},{cz}. Update cancelled without writing. Use a fresh v1.2 copy.')
            updates[rel][i]=raw
    count=sum(map(len,updates.values()))
    print(f'Validated {len(records)} chunks; {count} require an update, across {len(updates)} region files.')
    if args.check or not count:return
    backup=world.parent/(world.name+'-v1.2-backup-'+time.strftime('%Y%m%d-%H%M%S'))
    backup.mkdir(exist_ok=False);stage=backup/'staged'
    for rel,u in updates.items():
        path=world/rel
        if path.exists():
            copy=backup/'original'/rel;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,copy)
        rewrite_region(path,u,stage/rel)
        for i,b in u.items():
            if read_chunk(stage/rel,i)!=b:raise RuntimeError('Staged region validation failed')
    applied=[]
    try:
        for rel in updates:
            path=world/rel;path.parent.mkdir(parents=True,exist_ok=True);(stage/rel).replace(path);applied.append(rel)
    except BaseException:
        for rel in applied:
            original=backup/'original'/rel
            if original.exists():shutil.copy2(original,world/rel)
            else:(world/rel).unlink(missing_ok=True)
        raise
    print('Aracaju v1.3 installed. Original affected region files: '+str(backup/'original'))
if __name__=='__main__':main()
