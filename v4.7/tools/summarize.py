"""Reproduce the compact review list from a v47-inventory artifact."""
import csv, json, collections, sys
from pathlib import Path
src = Path(sys.argv[1])
stats = json.loads((src/'summary.json').read_text())['stats']
bins = collections.Counter()
sites = collections.defaultdict(list)
seen = set()
with (src/'buildings.csv').open() as f:
    for row in csv.DictReader(f):
        r = {k:int(v) for k,v in row.items()}
        if not r['review']:
            continue
        assert r['door'] and r['glass'] and 40<=r['columns']<=400
        assert not any(r[k] for k in ('bed','fixture','carpet','anchors','protected24','route_chunk','entity_chunk','v46'))
        point=(r['x']//256*256,r['z']//256*256)
        if r['osm_way'] in seen:
            continue
        seen.add(r['osm_way'])
        bins[point]+=1
        sites[point].append(r)
print('Rows flagged:',stats['review'],'Unique OSM ids:',len(seen))
with (src/'review.csv').open('w') as f:
    w=csv.writer(f)
    w.writerow(['tile_x','tile_z','count','osm_way','x','z','columns','door','glass','ladder','light'])
    for p,n in sorted(bins.items(),key=lambda i:(-i[1],i[0])):
        for r in sorted(sites[p],key=lambda r:r['osm_way']):
            w.writerow([*p,n,*[r[k] for k in ('osm_way','x','z','columns','door','glass','ladder','light')]])
print('Most candidates per 256x256 tile:',bins.most_common(5))
counts=collections.Counter()
with (src/'chunks.csv').open() as f:
    for r in csv.DictReader(f):
        counts['chunks']+=1
        counts['saved']+=int(r['entities'])
        counts['dense']+=int(int(r['entities'])>=100)
        counts['old_protected']+=int(int(r['protected24'])>0)
        counts['routes_in_terrain']+=int(int(r['route_points'])>0)
        counts['routes_at_doors']+=int(int(r['route_points'])>0 and int(r['door'])>0)
assert counts['chunks']==stats['chunks']==1391718
print(dict(counts))
(src/'crosscheck.json').write_text(json.dumps(dict(counts),indent=2))
