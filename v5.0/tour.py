import json,csv,sys,collections
from pathlib import Path
folder=Path(sys.argv[1]);out=Path(__file__).parent
report=json.loads((folder/'residential_validation.json').read_text())
s=json.loads((folder/'server_test_results.json').read_text())
a=json.loads((folder/'release_validation.json').read_text())
assert a['archive_crc_passed'] and s['success']
assert collections.Counter((tuple(t['pos']),t['block'],t['description']) for t in s['tests'])==collections.Counter((tuple(t['pos']),t['expected'],t['label']) for t in report['test_samples'])
rows=[]
for k,r in report['streets'].items():
 c=collections.Counter(h['kind'] for h in r['records']);cmd=''
 if 'visit' in r:
  x,y,z,yaw=r['visit']
  assert all(any(t['pos']==[x,j,z] and t['block']=='air' for t in s['tests']) for j in (y,y+1))
  cmd=f'/tp @s {x+.5} {y} {z+.5} {yaw} 0'
 rows.append([r['street'],r['way'],c['facade'],c['flowers'],cmd])
with (out/'streets.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['street','osm_way','facade_sections','flower_strips','command']);w.writerows(rows)
text="""# Ruas · Gå på opdagelse i Aracaju

Brug chatten i [Java 1.21.4 med Ruas](https://github.com/MRed1987/Aracaju/releases/tag/v5.0.0) og kommandoer aktiveret. Behold verdens datapakker. Tryk F3 for at gemme startpositionen. De negative Y-værdier er tilsigtede. Serveren har kontrolleret luft ved fødderne og hovedet. Selve teleporteringen er ikke afprøvet i klienten.

Feltet omkring en gade kan rumme flere ændringer, end du ser fra startpunktet. Antallet af facadefelter angiver sammenhængende murstykker. Samme bygning kan have flere. [Alle 50 udsnit](streets.csv) er registreret, også dem uden egnet besøgspunkt.

| Gade | Facadefelter | Blomsterbede | Kommando |
|---|---:|---:|---|
"""
for name,way,f,b,cmd in sorted(rows,key=lambda row:-(row[2]+row[3])):
 if cmd:text+=f'| [{name}](https://www.openstreetmap.org/way/{way}) | {f} | {b} | `{cmd}` |\n'
(out/'RUNDTUR.md').write_text(text)
print(report['verified_stats'],a['sha256'],a['bytes'])
