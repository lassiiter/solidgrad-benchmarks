"""Recompute v1.140 cost gates and actual work counts from saved rows."""
from pathlib import Path
from statistics import median
from collections import Counter
import json,sys
d=Path(__file__).parent
r=d.parent/'a6-replay-dacdaf15'
if not r.exists():r=Path('../solidgrad-benchmarks/results/architecture/a6-replay-dacdaf15')
def rows(n,where=d):
    return list(map(json.loads,open(where/(n+'.jsonl'))))
def key(x):return x['id'],x['n'],x['gap']
def checkprofile(p,ok,check,version):
    w=p['work']
    assert p['ok']==ok and w['full_builds']==1 and w['local_probes']==w['output_probes']==0
    assert ('fresh' in p)==('recapture' in p)==bool(check)
    if version!='old':assert w.get('slot_recaptures',0)==check
    return max(v[1] for v in p.values() if isinstance(v,list))
def timing(t):
    assert len(t)==11
    return median(t)/1000
outputs=('positions','normals')
baseline=rows('baseline',r)
expected=rows('results',r)
ids=list(map(key,baseline))
groups=['retained' if isinstance(a['positions'],dict) else 'recovered' if b['layout'] else 'topology' if b['positions'].startswith('TopologyChanged') else 'mesh' for a,b in zip(baseline,expected)]
assert len(set(ids))==96 and Counter(groups)==dict(retained=40,recovered=32,mesh=8,topology=16)
out={'counts':dict(Counter(groups)),'heap':{},'stages':{},'timings_us':{},'failed':[]}
for tag in ['old','rails','new']:
    heap=rows(tag+'-heap')
    profile=rows(tag+'-profile')
    assert list(map(key,heap))==list(map(key,profile))==ids
    if tag=='old':assert heap==rows('after-heap',r)
    for g,h,p in zip(groups,heap,profile):
        assert h['ok']==(g in ['retained','recovered'])
        for k in outputs:assert h[k]==checkprofile(p[k],h['ok'],int(g in ['mesh','recovered']),tag)
    out['heap'][tag]={}
    out['stages'][tag]={}
    for name in sorted(set(groups)):
        sub=lambda data:[row for g,row in zip(groups,data) if g==name]
        out['heap'][tag][name]={k:median(s[k] for s in sub(heap)) for k in outputs}
        stages=out['stages'][tag][name]={}
        for k in outputs:
            sample=[s[k] for s in sub(profile)]
            stages[k]={label:[median(s[label][i] for s in sample) for i in [0,1]] for label,v in sample[0].items() if isinstance(v,list)}
            limit=1.1*(96011 if name=='retained' else out['heap']['old'][name][k])
            if tag=='new' and out['heap'][tag][name][k]>limit:out['failed'].append(['heap',name,k])
    if tag=='rails':continue
    posed=rows(tag+'-posed')
    assert len(posed)==64
    for i,(p,v) in enumerate(zip(posed,rows('poses',r))):
        assert key(p)==('neighbor-'+str(i),v['spec']['n'],v['spec']['gap'])
        for k in outputs:checkprofile(p[k],isinstance(v[k],float),int(v['layout']),tag)
    out['timings_us'][tag]={}
    for run in ['run0','run1']:
        times=rows(tag+'-'+run)
        assert list(map(key,times))==ids
        assert [s['ok'] for s in times]==[s['ok'] for s in heap]
        table=out['timings_us'][tag][run]={}
        for name in sorted(set(groups)):
            table[name]={}
            for k in outputs:
                t=median(timing(x[k]) for x,g in zip(times,groups) if name==g)
                table[name][k]=t
                if tag=='new' and t>1.25*out['timings_us']['old'][run][name][k]+50:
                    out['failed'].append([run,name,k])
rigid=rows('rigid')
assert len(rigid)==64 and all(x['plain']==x['retained'] for x in rigid)
out['rigid']={}
for k in outputs:
    error=max(x['plain'][k] for x in rigid)
    assert error<1e-8
    def peaks(tag):
        measurements=rows(tag+'-rigid')
        assert len(measurements)==64
        assert all((p['id'],p['n'])==(q['id'],q['n']) for p,q in zip(measurements,rigid))
        return [checkprofile(p[k],True,0,tag) for p in measurements]
    a,b=peaks('old'),peaks('new')
    out['rigid'][k]=dict(max_error=error,before=median(a),after=median(b),higher=sum(y>x for x,y in zip(a,b)),lower=sum(y<x for x,y in zip(a,b)))
print(json.dumps(out,indent=2))
