"""Small synthetic region. Run with compiled ./scan in working directory."""
import struct, subprocess, tempfile, zlib
from pathlib import Path
def string(s):
    return struct.pack('>H',len(s))+s.encode()
def tag(kind,key):
    return bytes([kind])+string(key)
def sample(bits):
    names=['air','red_bed','glass_pane','oak_door','ladder','barrel','oak_leaves','light','red_carpet','chest']
    if bits==5:
        names+=['stone']*7
    pal=b''.join(tag(8,'Name')+string('minecraft:'+n)+b'\0' for n in names)
    per=64//bits
    words=[0]*((4096+per-1)//per)
    for i,k in [(0,1),(256,2),(per,3),(4095,4),(1,5),(2,6),(3,7),(4,8)]:
        words[i//per]|=k<<(bits*(i%per))
    data=tag(12,'data')+struct.pack('>I',len(words))+b''.join(struct.pack('>Q',n) for n in words)
    states=tag(10,'block_states')+data+tag(9,'palette')+struct.pack('>BI',10,len(names))+pal+b'\0'
    chunk=tag(10,'')+tag(3,'xPos')+struct.pack('>i',-32)+tag(3,'zPos')+bytes(4)+tag(9,'sections')+struct.pack('>BI',10,1)+states+b'\0\0'
    payload=zlib.compress(chunk)
    return (struct.pack('>I',513)+bytes(8188)+struct.pack('>IB',len(payload)+1,2)+payload).ljust(12288,b'\0')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'r.-1.0.mca'
    for bits in (4,5):
        p.write_bytes(sample(bits))
        values=list(map(int,subprocess.check_output(['./scan',p]).split()))
        assert values[:3]==[-32,0,1]
        assert dict(divmod(i,256) for i in values[3:])=={0:6,1:16,2:32,3:64,4:128,64//bits:1,255:8}
        print('PASS',bits,'bits')
