"""Reproduce the v1.2 world from a fresh v1.1 save, without changing the source.
Linux/WSL: Python 3.9+, C++17 compiler (g++), zlib development headers.
Windows: use WSL for the builder, or the prebuilt world archives.
"""
import argparse,hashlib,json,zipfile,struct,gzip,zlib,shutil,time,os,subprocess
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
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
        raise ValueError(f'Unsupported chunk compression: {method}')
def rewrite_region(path,updates,dest):
    old=path.read_bytes() if path.exists() else bytes(8192)
    if len(old)<8192:raise ValueError(f'Invalid region: {path}')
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
def apply_landmarks(world):
    updates=defaultdict(dict)
    records=json.loads((HERE/'manifest.json').read_text())
    archives={}
    try:
        for e in records:
            name=e['archive']
            if name not in archives:archives[name]=zipfile.ZipFile(HERE/name)
            raw=archives[name].read(e['file'])
            if digest(raw)!=e['after']:raise RuntimeError('Corrupt landmark archive: '+name)
            kind,cx,cz=e['kind'],e['cx'],e['cz'];rel=Path(kind)/f'r.{cx//32}.{cz//32}.mca';i=cx%32+32*(cz%32)
            before=digest(read_chunk(world/rel,i))
            if before==e['after']:continue
            if before!=e['before']:raise RuntimeError(f'Source does not match expected v1.1 + city pass: {kind}:{cx},{cz}. Use a fresh v1.1 save.')
            updates[rel][i]=raw
    finally:
        for z in archives.values():z.close()
    for rel,u in updates.items():
        path=world/rel;temp=path.with_suffix('.mca.v12tmp')
        rewrite_region(path,u,temp)
        for i,b in u.items():
            if read_chunk(temp,i)!=b:raise RuntimeError('Landmark verification failed')
        temp.replace(path)
    print(f'Verified and installed {sum(map(len,updates.values()))} landmark chunks.')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',help='Fresh Aracaju v1.1 save directory')
    parser.add_argument('output',help='New world directory (must not exist)')
    parser.add_argument('--workers',type=int,default=min(os.cpu_count() or 2,8))
    args=parser.parse_args()
    source=Path(args.source).resolve();output=Path(args.output).resolve()
    if not (source/'level.dat').is_file() or not (source/'arnis_one_world.json').is_file():raise SystemExit('Not an extracted Aracaju save.')
    if output.exists() or source==output or source in output.parents:raise SystemExit('Choose a new, non-existing output folder outside the source.')
    if args.workers<1:raise SystemExit('Workers must be positive.')
    if shutil.disk_usage(output.parent).free<9*1024**3:raise SystemExit('At least 9 GiB free disk space is needed.')
    # Never modify the source. Keep a staging world separate until validation finishes.
    stage=output.with_name(output.name+'.building')
    if stage.exists():raise SystemExit('A previous staging folder exists; move or remove it manually first.')
    work=output.with_name(output.name+'.v12-work')
    work.mkdir(exist_ok=False)
    exe=work/'refine'
    subprocess.run(['g++','-std=c++17','-O3','-pthread',str(HERE/'refine.cpp'),'-lz','-o',str(exe)],check=True)
    shutil.copytree(source,stage,ignore=shutil.ignore_patterns('session.lock'))
    subprocess.run([str(exe),str(source/'region'),str(work/'regions'),str(HERE/'protected_chunks.txt'),str(args.workers)],check=True)
    for p in (work/'regions').glob('*.mca'):p.replace(stage/'region'/p.name)
    apply_landmarks(stage)
    stage.rename(output)
    shutil.rmtree(work)
    print('Aracaju v1.2 ready:',output)
if __name__=='__main__':main()
