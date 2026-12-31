import json,csv,sys,collections
from pathlib import Path
src=Path(sys.argv[1]);out=Path(__file__).parent
report=json.loads((src/'residential_validation.json').read_text())
s=json.loads((src/'server_test_results.json').read_text())
a=json.loads((src/'release_validation.json').read_text())
assert a['archive_crc_passed'] and s['success']
assert collections.Counter((tuple(t['pos']),t['block'],t['description']) for t in s['tests'])==collections.Counter((tuple(t['pos']),t['expected'],t['label']) for t in report['test_samples'])
air={tuple(t['pos']) for t in s['tests'] if t['block']=='air'}
labels=dict(fence='Brede indgange med træhegn',gate='Små indgange med søjler')
trees={'dark_oak':'Mørk eg','acacia':'Akacie','spruce':'Gran'}
rows=[];visited=set()
for k,r in report['streets'].items():
 for h in r['records']:
  cmd=''
  if 'visit' in h:
   x,y,z,yaw,pitch=h['visit']
   assert {(x,y,z),(x,y+1,z)}<=air
   cmd=f'/tp @s {x+.5} {y} {z+.5} {yaw} {pitch}'
   visited.add((x,y,z))
  rows.append([r['street'],r['way'],h['kind'],h['wood'],*h['positions'][0],cmd])
with (out/'details.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['street','osm_way','type','wood','block_x','block_y','block_z','command']);w.writerows(rows)
text="""# Jardins · Rundtur

![Haveindgange set fra oven](indgange.svg)

Åbn [v5.3](https://github.com/MRed1987/Aracaju/releases/tag/v5.3.0) i Java 1.21.4 med kommandoer aktiveret. Behold de medfølgende datapakker. Gem dit startsted med F3. De negative højder er korrekte i denne verden. Lågerne står åbne fra starten. Højreklik for at lukke eller åbne dem. Serveren kontrollerede luft ved fødderne og hovedet. Selve teleporteringen er ikke testet i klienten.

[Alle ændringer](details.csv) viser første blok i hver tilføjelse. Kun kolonnen command angiver et beregnet besøgspunkt. Markeringerne er knyttet til gadeudsnit og er ikke husadresser.

"""
for kind,label in labels.items():
 if not any(r[2]==kind and r[-1] for r in rows):continue
 text+='## '+label+'\n\n| Gade | Træ | Kommando |\n|---|---|---|\n'
 for name,way,k,wood,_,__,___,cmd in sorted(rows):
  if k==kind and cmd:text+=f'| [{name}](https://www.openstreetmap.org/way/{way}) | {trees[wood]} | `{cmd}` |\n'
 text+='\n'
(out/'RUNDTUR.md').write_text(text)
print(report['verified_stats'],len(visited),a['sha256'],a['bytes'])
