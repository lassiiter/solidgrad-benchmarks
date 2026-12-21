import json,sys
from pathlib import Path
from statistics import median
d=Path(__file__).parent
get=lambda n:json.load(open(d/n))
old=json.load(open('../solidgrad-benchmarks/results/architecture/a0-native-99004d31/native.json'))
def heap(data):
 samples=data['samples']
 return [median(r[k]['live_bytes'] for r in samples) for k in ('capture','first')]+[median(max(step['peak_bytes'] for step in r.values() if isinstance(step,dict)) for r in samples)]
new={**get('recorded.json'),**get('fillet-trace.json')}
assert len(new)==10
mem={}
for k,row in new.items():
 a,b=heap(old[k]),heap(row)
 mem[k]=[a,b]
 assert all(y<=1.25*x+16384 for x,y in zip(a,b)),(k,a,b)
 assert all(s['after_drop_bytes']==0 for s in row['samples'])
print('fillet heap',mem['fillet_all'])
def phase(pairs,k,idx):
 return median(median(row[idx] for row in pair[k]) for pair in pairs)
def costs(z):
 t=get(z+'.json')
 assert t.keys()==new.keys()
 timing={}
 fail=[]
 for name,r in t.items():
  assert len(r['pairs'])==3
  assert all(len(pair[k])==15 for k in ['capture','recorded'] for pair in r['pairs'])
  vals=[]
  for i in range(4 if name=='fillet_all' else 6):
   x,y=[phase(r['pairs'],k,i) for k in ['capture','recorded']]
   if y>1.25*x+0.05 and i<5:fail.append((name,i,x,y))
   vals.append([x,y])
  timing[name]=vals
 print(z,timing['fillet_all'],'fail',fail,'max scaled error',max(v['max_scaled_error'] for v in t.values()))
 return dict(ms=timing,failed=fail)
result=dict(heap=mem,timing={k:costs(k) for k in sys.argv[1:]})
(d/'budgets.json').write_text(json.dumps(result,indent=2)+'\n')
