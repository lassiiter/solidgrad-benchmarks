"""Retest the v1.140 wider edit cost gates at exact support changes."""
from collections import Counter
from pathlib import Path
from statistics import median
import json
d=Path(__file__).parent
src=d/'checks' if (d/'checks').exists() else d
m=d.parent/'a6-cap-frames-e76135fb'
if not m.exists():m=Path('../solidgrad-benchmarks/results/architecture/a6-cap-frames-e76135fb')
r=m.parent/'a6-replay-dacdaf15'
def rows(name,where=src):
    return list(map(json.loads,open(where/(name+'.jsonl'))))
def key(x):return x['id'],x['n'],x['gap']
base=rows('baseline',r)
expected=rows('results',r)
ids=list(map(key,base))
assert ids==list(map(key,expected))
groups=['retained' if isinstance(a['positions'],dict) else 'recovered' if b['layout'] else 'topology' if b['positions'].startswith('TopologyChanged') else 'mesh' for a,b in zip(base,expected)]
assert len(set(ids))==96 and Counter(groups)==dict(retained=40,recovered=32,mesh=8,topology=16)
out=dict(counts=dict(Counter(groups)),heap={},timings_us={},failed=[])
previous=json.load(open(r/'summary.json'))['heap']['after']
def summarize(values,clock=False):
    assert list(map(key,values))==ids
    assert all(x['ok']==(g in ('retained','recovered')) for x,g in zip(values,groups))
    def value(x):
        if not clock:return x
        assert len(x)==11
        return median(x)/1000
    return {g:{k:median(value(x[k]) for x,h in zip(values,groups) if h==g) for k in ('positions','normals')} for g in sorted(set(groups))}
for tag in ('old','new'):
    out['heap'][tag]=summarize(rows('new-heap',m if tag=='old' else src))
    out['timings_us'][tag]={run:summarize(rows(tag+'-'+run),True) for run in ('run0','run1')}
for g,row in out['heap']['new'].items():
    for k,v in row.items():
        if v>1.1*(96011 if g=='retained' else previous[g][k]):out['failed'].append(['heap',g,k])
        for run,t in out['timings_us']['new'].items():
            if t[g][k]>1.25*out['timings_us']['old'][run][g][k]+50:out['failed'].append([run,g,k])
print(json.dumps(out,indent=2))
