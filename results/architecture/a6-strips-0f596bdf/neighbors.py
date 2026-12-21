"""Validate the earlier 48 crossing edits even where the short wall station count changes."""
from pathlib import Path
import json,sys
a=Path('../solidgrad-benchmarks/results/architecture/a6-mixed-afae0450/near.jsonl')
def rows(p):return list(map(json.loads,p.read_text().splitlines()))
before,after=rows(a),rows(Path(sys.argv[1]))
assert len(before)==len(after)==48
changed=[]
for i,(a,b) in enumerate(zip(before,after)):
    if a!=b:changed.append(i)
    for side in ['before','after']:
        old=a.pop(side)
        x=b.pop(side)
        s=x['step']
        assert s['valid'] and s['solids']==1 and max(s[k] for k in ('values','bounds','mouth'))<=1e-8
        assert x['mesh']['paired'] and x['mesh']['min_area']>0 and x['mesh']['volume']>0
        assert max(x['motion'],*x['rates'].values())<=1e-8
        assert x['stats']==old['stats']
    assert all('failure' in e for k in ['forward','back'] for e in b[k])
    for k in ['forward','back','reset','again']:
        assert [isinstance(e,dict) for e in a.pop(k)]==[isinstance(e,dict) for e in b.pop(k)]
    if Path(sys.argv[1]).name=="small.jsonl":
        assert a["theta"][:3]==b["theta"][:3]==b["edit"][:3]
        center=(a["theta"][3]+a["edit"][3])/2
        for key,delta in [("theta",-5e-7),("edit",5e-7)]:
            a.pop(key)
            assert abs(b.pop(key)[3]-center-delta)<1e-13
    assert a==b
print('48 crossings passed, changed rows',changed)
