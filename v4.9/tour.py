"""Generate visit points from the exact published report and server results."""
import json,sys,csv,collections
from pathlib import Path
src=Path(sys.argv[1]);out=Path(__file__).parent
report=json.loads((src/'residential_validation.json').read_text())
server=json.loads((src/'server_test_results.json').read_text())
archive=json.loads((src/'release_validation.json').read_text())
assert server['success'] and archive['archive_crc_passed']
key=lambda pos,block,kind:(tuple(pos),block,kind)
expected=collections.Counter(key(r['pos'],r['expected'],r['label']) for r in report['test_samples'])
actual=collections.Counter(key(r['pos'],r['block'],r['description']) for r in server['tests'])
assert actual==expected
seen=set();rows=[];short=[];labels={'reading':'læseplads','seating':'siddeplads','table':'bord','shelves':'reol'}
for room in report['rooms']:
 if not room['groups']:continue
 y=room['floor']+1
 g=room['groups'][0];x,z=g['approach'];a,b=g['look']
 assert actual[((x,y,z),'air','approach')]>0
 yaw={(1,0):-90,(-1,0):90,(0,1):0,(0,-1):180}[a-x,b-z]
 cmd=f'/tp @s {x+.5} {y} {z+.5} {yaw} 23'
 assert cmd not in seen;seen.add(cmd)
 row=[int(room['tile']),*room['entry'],room['area'],', '.join(labels[g['kind']] for g in room['groups']),cmd]
 rows.append(row)
assert len(rows)==report['verified_stats']['furnished_rooms']
with (out/'rooms.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['field','door_x','door_y','door_z','floor_cells','groups','command']);w.writerows(rows)
text="""# Rundtur i Espaços

Åbn v4.9 i Java 1.21.4 med de medfølgende datapakker og kommandoer aktiveret. Gem din startposition med F3. De negative Y-koordinater er tilsigtede. Hver kommando placerer dig på en plads, hvor serveren har bekræftet luft ved fødderne. Selve teleporteringen er ikke testet i klienten.

[Alle besøgspunkter](rooms.csv) · [Før og efter](https://github.com/MRed1987/Aracaju/releases/tag/v4.9.0)

| Felt | Gulv i blokke | Inventar | Kommando |
|---|---:|---|---|
"""
for r in sorted(rows,key=lambda a:(-len(a[-2].split(',')),-a[4])):
 if any(rr[0]==r[0] for rr in short):continue
 short.append(r)
 text+=f'| {r[0]} | {r[4]} | {r[5]} | `{r[6]}` |\n'
 if len(short)==10:break
(out/'RUNDTUR.md').write_text(text)
print(report['verified_stats'],len(rows),short[0],archive['sha256'])
