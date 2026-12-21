"""Run offline with the previous closure archive as a sibling."""
from pathlib import Path
from statistics import median
from collections import Counter
import gzip,json,sys
d=Path(__file__).parent
before=d.parent/'a6-tilted-mesh-07d2377f'
if not before.exists():before=Path('../solidgrad-benchmarks/results/architecture/a6-tilted-mesh-07d2377f')
def rows(name,src=d):
    p=src/(name+'.jsonl')
    with p.open() if p.exists() else gzip.open(str(p)+'.gz','rt') as f:return list(map(json.loads,f))
def stats(xs):
    q=list(xs)
    return dict(n=len(q),median=median(q),peak=max(q))
def test(xs,lim=1e-6):
    q=list(xs)
    return dict(**stats(q),above=sum(v>lim for v in q))
def match(a,b):
    assert all(a[k]==b[k] for k in ['i','form','offset','group','n'])
out={}
old,new=rows('candidate',before),rows('candidate')
assert len(old)==len(new)==192
for a,b in zip(old,new):
    match(a,b)
    assert a['local']==b['local']
    assert {k:v for k,v in a['placed'].items() if k!='motion'}=={k:v for k,v in b['placed'].items() if k!='motion'}
    assert b['placed']['inertia']==b['local']['inertia']
    for x in [b['local'],b['placed']]:
        assert x['motion']['check'] is None
        assert x['area']>0 and x['signed']>0 and x['bad']==x['duplicates']==0
        assert x['euler']==(2 if b['form']=='prism' else 0)
        if b['n']==48:
            v=x['step']
            assert v['valid'] and v['solids']==v['shells']==1 and v['volume']<1e-8
out['pairs']=len(old)
out['edited_motion_records']=sum(x!=y for x,y in zip(old,new))
for name in ['reverse','study','refusal','shift-new','mesh','seams']:
    assert rows(name)==rows(name,before),name
g=rows('study')[:192]
assert len(g)==192 and sum('failure' in v for v in g)==20
out['inertia']={k:test((v[k] for v in g if k in v),1e-8) for k in ['signed','transpose','physical','reverse']}
for k in ['signed','transpose']:assert out['inertia'][k]['above']==0 and out['inertia'][k]['n']==172
for name,spin,laws,split,trace,pairs in [('parent',rows('spin',before),rows('laws-before'),rows('split-before'),rows('before-trace'),old),('kernel',rows('spin'),rows('laws'),rows('split'),rows('after-trace'),new)]:
    summary=out[name]={}
    assert len(spin)==len(laws)==len(trace)==192 and len(split)==240
    cause=Counter()
    for i,(s,x,y) in enumerate(zip(spin,pairs,laws)):
        match(s,x);match(s,y)
        for place in ['local','placed']:
            t=trace[i//2*2+int(place=='placed')]
            assert len(t['rails'])==2 and all(w['steps']==8 and w['len']==18 for w in t['rails'])
            u=t['heap'][i%2]
            assert u['n']==s['n'] and u['nodes']==x[place]['vertices']
            assert u['boundary']==2*s['n']-32
            v=s[place]['jvp']
            axis=any(min(r['axis_residual'])>=1e-9 for r in t['rails'])
            replay=any(r['replay']>=1e-8 for r in t['rails'])
            dropped=u['sketch']!=28 or u['boundary']!=u['interior']
            assert dropped==(v['peak']>1e-6)
            if name=='kernel' or place=='local':assert not dropped
            if dropped:
                cause['axis' if axis else 'replay' if replay else 'interior']+=1
            seed=y[place]['seed']
            assert seed['analytical_steps']>0 and not seed['local_probe_steps'] and not seed['full_fallback_params']
    summary['first_loss']=dict(cause)
    summary['heap']={str(n):{key:stats(h[key] for t in trace for h in t['heap'] if h['n']==n) for key in ['peak','live']} for n in [48,128]}
    for place in ['local','placed']:
        z=summary[place]={}
        z['spin']={form:test(x[place]['jvp']['peak'] for x in spin if x['form']==form) for form in ['cut','prism']}
        z['spin_fd']=[dict(refused=sum('failure' in x[place]['fd'][i] for x in spin),peak=max((x[place]['fd'][i]['peak'] for x in spin if 'peak' in x[place]['fd'][i]),default=None)) for i in range(3)]
        z['same_plan']={key:stats(e[key] for x in pairs for e in x[place]['motion']['edits'].values()) for key in ['position','weighted']}
        for k in ['2','0','13','14']:
            e=[y[place]['axes'][k] for y in laws]
            z[k]={j:test(x[j] for x in e) for j in ['jvp','combined','vertex','normal','transpose','normal_fd']}
            if name=='kernel':
                assert z[k]['jvp']['above']==0
                assert max(z[k][j]['peak'] for j in ['combined','vertex','normal','transpose'])<1e-8
            if k=='2':
                comparable=[x['fresh'] for x in e if x['fresh']!='different']
                z['fresh']=dict(different=len(e)-len(comparable),**{j:stats(x[j] for x in comparable) for j in ['position','normal']})
    for key,axis in [('split',False),('oblique',True)]:
        cases=[x for x in split if bool(x['turn'])==axis]
        assert len(cases)==(48 if axis else 192)
        if not axis:
            for x,y in zip(cases,pairs):match(x,y)
        assert all(x['open']==0 for x in cases)
        summary[key]={j:test(x[j] for x in cases) for j in ['spin','shift','mixed','sum','angular','translation','reverse']}
        if name=='kernel':assert max(x['peak'] for x in summary[key].values())<1e-8
assert out['parent']['first_loss']==dict(axis=52,replay=22,interior=8)
floor=rows('roundoff')
assert len(floor)==192
out['roundoff']={}
for side in ['local','placed']:
    for k in ['2','12']:
        out['roundoff'][side+k]=[dict(refused=sum('failure' in x[side][k][i] for x in floor),**stats(x[side][k][i]['error'] for x in floor if 'error' in x[side][k][i])) for i in range(3)]
changes=Counter()
current,previous=rows('layout'),rows('layout-before')
assert len(current)==len(previous)==192
for x,y,z in zip(current,previous,rows('laws')):
    match(x,y);match(x,z)
    assert x['edits']==y['edits']
    assert max(x['common'],y['common'])<1e-8
    assert all(e['signature'] for e in x['edits'])
    mismatch=any(not e['layout'] for e in x['edits'])
    assert mismatch==(z['placed']['axes']['2']['fresh']=='different')
    size=any(e['edited']!=e['base'] for e in x['edits'])
    changes[x['form']+('_size' if size else '_fixed' if mismatch else '_stable')]+=1
out['layouts']=dict(changes)
out['common']=stats(x['common'] for x in current)
if 'no-cost' not in sys.argv:
    costs=rows('costs')
    assert len(costs)==192
    for i,x in enumerate(costs):
        match(x,new[i])
        assert all(len(u)==11 for u in x['ns'])
    out['time_us']={}
    for form in ['cut','prism']:
        for n in [48,128]:
            g=[x['ns'] for x in costs if x['form']==form and x['n']==n]
            out['time_us'][form+str(n)]={action:[stats(median(r[k] for r in x[j])/1000 for x in g) for j in [0,1]] for k,action in enumerate(['capture','spin'])}
print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
