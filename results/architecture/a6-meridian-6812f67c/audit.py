"""Recheck the geometry-derived and independent rigid motion results."""
from collections import Counter
from statistics import median
from pathlib import Path
import gzip,json,sys,hashlib
d=Path(__file__).parent
b=d.parent if (d.parent/'a6-volume-fa2556c5').exists() else Path('../solidgrad-benchmarks/results/architecture')
vol=b/'a6-volume-fa2556c5'
def rows(k,p=d):
    f=p/(k+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:return list(map(json.loads,stream))
def stats(a):
    a=list(a)
    return dict(n=len(a),peak=max(a),median=median(a))
o={}
joins=rows('joins')
assert len(joins)==24
assert all(len(x['joins'])==(2 if int(x['id'].split('-')[0]) in [81,87,113,119] else 0) for x in joins)
pairs=[x['joins'] for x in joins if x['joins']]
for f,g in pairs:
    assert f['height']>0 and g['height']<0 and f['surface']==g['neighbor'] and g['surface']==f['neighbor']
    assert all(x['xyz']==y['xyz'] for x,y in zip(f['ends'],reversed(g['ends'])))
    assert all(x['old']>1.4 for x in g['ends'])
o['join']=dict(pairs=len(pairs),miss=sum(x['old']>1e-9 for f,g in pairs for x in f['ends']),peak=max(x['old'] for f,g in pairs for x in f['ends']))
def summarize(group):
    return dict(stations=sum(x['count'] for x in group),velocity=[max(x['velocity'][i] for x in group) for i in range(4)],
         misses=sum(x['velocity'][2]>1e-7 for x in group),**{k:stats(x[k] for x in group) for k in ['center','gap','adjoint','load','normal_angle','normal_other']})
changed=[]
for key,group,count in [('analytic','core',48),('analytic','random',96),('pose','tilted',96)]:
    def sample(version):
        r=rows(key+'-'+version)
        return r if key=='pose' else r[:48] if group=='core' else r[48:]
    a,z=sample('old'),sample('new')
    assert len(z)==count and len(set((x['id'],x['n']) for x in z))==count
    for x,y in zip(a,z,strict=True):
        for k in ['id','n','signature','faces','split','center_ids','count','gap','steps']:
            assert x[k]==y[k],(k,x['id'],y['id'])
        assert len(y['faces'])==1+int(y['split'])
        assert y['steps']['full_fallback_params']==y['steps']['local_probe_steps']==0
        assert y['velocity'][2]<1e-7 and max(y['adjoint'],y['load'],y['normal_angle'])<1e-8
        assert max(y['velocity'])<1e-7
        if y['id'].endswith('-local'):assert max(y['velocity'])<1e-8
        if x!=y:
            assert x['split'] and x['velocity'][2]>1e-7
            changed.append((x['id'],x['n']))
    o[group]={'old':summarize(a),'new':summarize(z)}
o['changed']=len(changed)
a=rows('split-rate',vol)
z=rows('split_rate')
assert len(a)==len(z)==96
for x,y in zip(a,z):
    assert x['layout'] and y['layout'] and not y['outliers']
    assert all(x[k]==y[k] for k in ['id','n','place','x','dt'])
    if not x['outliers']:assert x==y
    else:assert x['err']>y['err']
o['central']={}
for dt in (1e-4,1e-5):
    o['central'][str(dt)]={k:stats(x['err'] for x in seq if x['dt']==dt) for k,seq in [('old',a),('new',z)]}
base=rows('probes',vol)
r=rows('rates')
assert len(r)==32
for x,y in zip(base,r,strict=True):
    assert {k:v for k,v in x.items() if k!='motion'}=={k:v for k,v in y.items() if k!='motion'}
    if not x['keep']:assert x==y
    else:
        assert x['motion']['roots']==y['motion']['roots'] and x['motion']['rate']==y['motion']['rate']
        assert y['motion']['adjoint']<1e-8
def diffs(values):
    out={}
    for dt in (1e-4,1e-5):
        v=[e for x in values if x['keep'] for e in x['motion']['edits'] if e['dt']==dt]
        assert len(v)==64 and all(e['fresh']['same'] for e in v)
        out[str(dt)]={k:{z:stats(e[k][z] for e in v) for z in [k,'normal']} for k in ['fresh','frozen']}
    return out
o['all_inputs']={'old':diffs(base),'new':diffs(r)}
if 'quick' not in sys.argv:
    runs=rows('bench')
    assert len(runs)==48
    o['cost']={}
    for k,task in enumerate(['capture','forward','reverse']):
        pair=[[median(t[k] for t in group)/1e3 for group in x['ns']] for x in runs]
        assert all(len(v)==11 for x in runs for v in x['ns'])
        o['cost'][task]=dict(old_us=median(x for x,y in pair),new_us=median(y for x,y in pair),ratio=median(y/x for x,y in pair))
print(json.dumps(o,sort_keys=True,indent=2))
