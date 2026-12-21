"""All controls, failures and independent errors. Also works on compressed data."""
from pathlib import Path
from statistics import median
import gzip,json,sys
d=Path(__file__).parent
def rows(name):
    file=d/(name+'.jsonl')
    with (file.open() if file.exists() else gzip.open(str(file)+'.gz','rt')) as stream:
        return list(map(json.loads,stream))
def stats(v):
    v=list(v)
    return dict(n=len(v),median=median(v),peak=max(v))
def aggregate(group):
    assert all(x['stats']['boolean_provenance_steps']>0 and not x['stats']['local_probe_steps'] and not x['stats']['full_fallback_params'] for x in group)
    out={k:dict(**stats(x[k] for x in group),miss=sum(x[k]>=1e-8 for x in group)) for k in 'transpose signed reverse jacobian physical forward'.split()}
    for j,step in enumerate(['1e-4','1e-5']):
        edits=[r for x in group for r in x['edits'][j]]
        ok=[r for r in edits if 'signed'in r]
        out[step]=dict(all=len(edits),failed=len(edits)-len(ok),different=sum(not r['same'] for r in ok),signed=stats(r['signed'] for r in ok),tensor=stats(r['tensor'] for r in ok))
    return out
before,after,study=map(rows,['original','reverse','study'])
past=d.parent/'a6-stock-64872309' if (d/'manifest.json').exists() else Path('../solidgrad-benchmarks/results/architecture/a6-stock-64872309')
parent=list(map(json.loads,gzip.open(past/'study.jsonl.gz')))
assert len(parent)==216
assert len(before)==len(after)==192 and len(study)==216
changed=[];kept=[];fails=[];openings=[]
for i,(x,y,v) in enumerate(zip(before,after,study[:192],strict=True)):
    assert all(x[k]==y[k]==v[k] for k in ['id','scale','order','radii'])
    if 'failure' in x:
        assert x==y and v['failure']==x['failure']
        (fails if 'CadBuildError' in x['failure'] else openings).append(i)
        continue
    assert abs(y['signed']-v['signed'])<1e-11
    assert x['stats']==y['stats']
    if x['order']=='before':
        assert x==y and parent[i]==v
        kept.append(i)
    else:changed.append(i)
assert list(map(len,[changed,kept,fails,openings]))==[88,76,20,8]
assert [v['id'] for v in before if v.get('signed',0)>=1e-8]==['71','87','103','119']
assert max(after[i]['signed'] for i in changed+kept)<1e-8
out=dict(build_refused=len(fails),closed_required=len(openings))
for k,idx in [('final',changed),('operands',kept),('all',sorted(changed+kept)),('variants',range(192,216))]:
    out[k]=aggregate([study[i] for i in idx])
    out[k+'_parent']=aggregate([parent[i] for i in idx])
    assert out[k]['transpose']['miss']==out[k]['signed']['miss']==0
assert out['final']['reverse']['miss']==out['final']['physical']['miss']==out['final']['jacobian']['miss']==0
arms=[]
for row in rows('arms'):
    i,place=row['id'].split('-')
    x=next(t for t in parent[:192] if t['id']==i and t['scale']==.001 and t['radii']==(0 if place=='local' else 1e8) and t['order']==('before' if place=='before' else 'after'))
    gap=x['g'][2]-x['dot'][2]
    arms.append(abs(gap-row['predicted']))
assert len(arms)==24 and max(arms)<1e-12
out['arm_residual']=stats(arms)
poses=[]
for x,y,m in zip(rows('shift-old'),rows('shift-new'),rows('mesh'),strict=True):
    assert all(x[k]==y[k]==m[k] for k in ['i','offset','form'])
    assert all(x[k]==y[k] for k in ['mesh','layout','paired','min_area','gap','local'])
    assert m['local']['bad']==0
    assert (m['placed']['bad']==0)==y['paired']
    if not y['paired']:
        assert x==y and 'closed capture' in y['placed']['failure']
        assert all(len(v['uses'])==1 for v in m['placed']['offending'])
    else:
        assert y['exact'] and y['min_area']>0
        assert y['local']['inference']==y['local']['tensor']
    poses.append((x,y,m))
assert len(poses)==48
out['poses']=dict(n=len(poses),open=[y['i'] for x,y,m in poses if not y['paired']],
    restored=sum('failure' in x['placed'] and y['paired'] for x,y,m in poses),
    exact=sum(y.get('exact',False) for x,y,m in poses),
    changed_layout=sum(not y['layout'] for x,y,m in poses),
    gaps=stats(m['placed']['bad'] for x,y,m in poses if not y['paired']),
    boundary=sum(m['placed']['bad'] for x,y,m in poses),
    residual=stats(m['placed']['max_residual'] for x,y,m in poses),
    previous={k:stats(x['errors'][k] for x,y,m in poses if 'errors' in x) for k in ['jac','reverse','tensor']})
for x in study[192:]:
    assert x['transpose']<1e-8 and x['reverse']<1e-8 and x['physical']<1e-8
    g=x['g']
    assert g[7]==-g[10] and g[8]==-g[11] and g[9]==g[12]==g[13]==0.
idx=sorted(changed+kept)
memory=rows('memory')
assert [x['i'] for x in memory]==idx
out['memory']={k:stats(x[k] for x in memory) for k in ['bind_peak','retained','cached','jac']}
if 'quick' not in sys.argv:
    runs=rows('costs')
    assert [x['i'] for x in runs]==idx
    seen={}
    for x in runs:
        a,b=x['ns']
        assert len(a)==len(b)==11
        seen[x['i']]=[[median(v) for v in zip(*trial)] for trial in (a,b)]
    for k,group in [('final',changed),('operands',kept)]:
        vals=[seen[i] for i in group]
        cost=dict()
        for j,name in enumerate(['capture','first','cached','jac','inference','inference_with_value']):
            cost[name]=dict(candidate_us=stats(b[j]/1000 for a,b in vals))
            cost[name].update(parent_us=stats(a[j]/1000 for a,b in vals),ratio=median(b[j]/a[j] for a,b in vals))
        cost['jac_to_cached']=median(b[3]/b[2] for a,b in vals)
        out[k]['timing']=cost

negative=rows('refusal')
assert [r['case'] for r in negative]==['stock_turn','lost_capture','blind','above','retained']
for r in negative:
    for name in ['weighted','zero']:
        assert (isinstance(r[name],dict) and 'failure' in r[name])==(r['case']!='retained')
assert negative[0]['inertia']==negative[-1]['inertia']==negative[1]['inertia']

if 'quick' not in sys.argv:
    def checks(name):
        if (d/'manifest.json').exists():return rows(name)
        return list(map(json.loads,open(d.parent/'a6-centroid-reg/checks'/(name+'.jsonl'))))
    dev=checks('measure-dev')
    old=list(map(json.loads,open(past.parent/'a6-reverse-9d742691/measure.jsonl')))
    changed=0
    for x,y in zip(old,dev,strict=True):
        for r in (x,y):
            r.pop('microseconds')
            assert r['minimum']>0 and max(r['errors'].values())<1e-8
        assert all(x[k]==y[k] for k in ('id','n','reuse'))
        changed+=int(x!=y)
    assert len(dev)==832
    out['development']=dict(n=len(dev),changed=changed,peak=max(max(x['errors'].values()) for x in dev))
    out['confirmation_vs_initial_archive']=json.load(open(d/'regression.json'))['confirmation']['changed']
    previous=rows('parent-confirmation')
    current=checks('confirmation')
    assert len(previous)==len(current)==96
    out['confirmation_vs_parent']=sum(a!=b for a,b in zip(previous,current))
    assert out['confirmation_vs_parent']==48
    def delta(a,b):
        if a==b:return 0.
        if isinstance(a,list):return max(delta(x,y) for x,y in zip(a,b,strict=True))
        if isinstance(a,dict):
            assert a.keys()==b.keys()
            return max(delta(a[k],b[k]) for k in a)
        assert type(a)==type(b)==float
        return abs(a-b)
    out['confirmation_max_change']=delta(previous,current)
    assert out['confirmation_max_change']<1e-8
    assert json.load(open(d/'regression.json'))['confirmation']['audit']['passed']
print(json.dumps(out,indent=2,sort_keys=True,allow_nan=False))
