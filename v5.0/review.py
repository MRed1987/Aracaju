from frontage import *
def review(folder):
 meta=json.loads((folder/'audit.json').read_text())
 summary=[]
 for k,r in meta.items():
  with np.load(folder/(k+'.npz')) as d:a=plan(k,r,d)
  row=dict(tile=k,street=r['street'],**a.stats)
  for kind in ('facade','flowers'):
   row[kind]=sum(h['kind']==kind for h in a.records)
   row[kind+'_blocks']=sum(h['blocks'] for h in a.records if h['kind']==kind)
  summary.append(row)
 print(collections.Counter({n:sum(r[n] for r in summary) for n in summary[0] if n not in ('tile','street')}))
 for row in sorted(summary,key=lambda r:-r['facade_blocks'])[:8]:print(row)
 (folder/'summary.json').write_text(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':review(Path(sys.argv[1]))
