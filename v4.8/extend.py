import csv,collections,sys
from pathlib import Path
root=Path(sys.argv[1])
known={(int(r['x'])//16,int(r['z'])//16) for r in csv.DictReader(open(root/'buildings.csv'))}
def outside(x,z):
 return all((x+i,z+j) not in known for i in range(-4,5) for j in range(-4,5))
groups=collections.defaultdict(list)
for r in csv.DictReader(open(root/'chunks.csv')):
 if r['door']=='0' or r['glass']=='0':continue
 if any(int(r[k]) for k in ('entities','protected24','route_points','fixture','carpet','bed','ladder')):continue
 x,z=int(r['cx']),int(r['cz'])
 if outside(x,z):groups[x//8,z//8].append((x,z))
print(len(groups),sum(map(len,groups.values())))
with open('v4.8/supplement.csv','w') as f:
 w=csv.writer(f);w.writerow(['x_min','z_min','chunks','example_cx','example_cz'])
 for (x,z),ls in sorted(groups.items(),key=lambda i:(-len(i[1]),i[0]))[:100]:
  w.writerow([x*128,z*128,len(ls),*min(ls)])
