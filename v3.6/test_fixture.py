import tempfile,math,json
from pathlib import Path
from planner import *
from models import Library
import build
def run():
 with tempfile.TemporaryDirectory() as d:
  l=Library(Path(d));assert 'ogival_ivory' in l.geo and 'museum_case' in l.geo and 'school_desk_pair' in l.geo
  initial=len(l.geo);n=l.sign('Palácio Olímpio Campos','Palácio Olímpio Campos','CULTURA') if False else l.sign('named_plaque','Palácio Olímpio Campos','CULTURA E MEMÓRIA')
  assert n.startswith('named_plaque_') and l.sign('named_plaque','Palácio Olímpio Campos','CULTURA E MEMÓRIA')==n
  assert len(list((Path(d)/'assets/aracaju/items').glob('*.json')))==initial+1
  for k,m in GEO.items():
   for p in m['parts']:assert all(a<b for a,b in zip(p['from'],p['to']))
   for y in (0,90,180,270):assert volumes(k,[10.5,-1500,20.5],y)
  for y in (0,90,180,270):
   direction=rotate([0,-1],y);p=np.array([.5,.5])+direction*.535
   for k in ('ogival_ivory','named_plaque','pilaster_ivory','classical_pediment'):
    for x,h,z in volumes(k,[p[0],5.5,p[1]],y):assert (x,z)!=(0,0),(k,x,h,z,y)
  assert normal('Palácio Olímpio Campos')=='palacio olimpio campos'
  assert ref({'name':'Catedral Metropolitana de Aracaju'})=='catedral'
  assert ref({'name':'RioMar Shopping'})=='riomar'
  assert cat({'building':'school'})=='education'
  a={'type':'way','id':1,'tags':{'building':'yes'}};poly=Polygon([(0,0),(10,0),(10,10),(0,10)])
  p={'type':'node','id':2,'tags':{'name':'Escola Maria','amenity':'school'}}
  features=[(p,Point(5,5),'education')]
  match=feature_match(a,poly,features,STRtree([x[1] for x in features]))
  assert match[1]=='education' and match[0]['matched_feature']['id']==2
  p={'type':'way','id':3,'tags':{'name':'Campus','amenity':'university'}}
  features=[(p,poly.buffer(90),'education')]
  assert feature_match(a,poly,features,STRtree([x[1] for x in features])) is None
  write(Path(d)/'numpy.json',{'coordinates':[np.int64(12),np.float64(3.2)]})
  print('PASS original model assets, full voxel geometry, named sign and public source association')
if __name__=='__main__':run()
