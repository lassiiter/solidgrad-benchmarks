"""Offline audit. No CAD kernel, Python extension or OCCT required."""
import json,gzip,hashlib
from pathlib import Path
from collections import Counter
from statistics import median
d=Path(__file__).parent
b=d.parent if (d.parent/'a6-arcs-7144d700').exists() else Path('../solidgrad-benchmarks/results/architecture')
old=b/'a6-arcs-7144d700'
l=b/'a6-closure-a0b5f546'
def rows(k,p=d):
    f=p/(k+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:return list(map(json.loads,stream))
def stats(v):
    v=list(v)
    return dict(n=len(v),miss=sum(x>1e-8 for x in v),peak=max(v),median=median(v))
def ids(seq):return [int(x['id']) for x in seq]
def worst(group,keys):return {k:max(x[k] for x in group) for k in keys.split()}
raw=rows('decision')
a=rows('after-native',l)
z=rows('after-native')
base=rows('after',old)
new=rows('after')
local=rows('local-surfaces',old)
programs=rows('programs',l)
controls={tuple(x['theta']):x for x in rows('control',l)}
assert all(ids(seq)==list(range(337)) for seq in [raw,a,z,base,new,local,programs])
focus=[i for i,r in enumerate(a) if 'planes' in local[i] and 'InvertedVolume' in r.get('failure','')]
extra=[i for i,r in enumerate(z) if r!=a[i]]
assert len(focus)==21 and len(extra)==8 and set(extra)<=set(focus)
o=dict(focus=focus,extra=extra)
def failures(vals):
    return Counter(x['raw'].get('reason','OpenBoundary') for i,x in enumerate(vals) if 'planes' in local[i] and 'failure' in x)
o['initial']=failures(a);o['remaining']=failures(z)
cases=[raw[i] for i in focus]
assert all(not r['paired'] and r['inverted'] and not r['flagged'] for r in cases)
for r in cases:
    for key in ['stock','tool','result']:
        q=r[key]
        assert (q['world']<0)==(key=='result') and q['native']*q['world']>0
    assert not r['result']['exact_equal'] and r['result']['unpaired']>0
o['trace']=dict(general=sum('paired' in r for r in raw),stage=Counter(v['decline'] for v in cases),
    cap_errors=sum(r['result']['cap_wrong']>0 for r in cases),
    near_positive=sum(r['result']['local']>0 for r in cases),
    open_range=[f(r['result']['unpaired'] for r in cases) for f in (min,max)],
    volume_error=max(abs(x['native']/x['world']-1) for x in (r['result'] for r in cases)))
assert a[60]['input_gap']==a[61]['input_gap']==0 and 'body' in z[46]
kept=[i for i in range(337) if 'body' in a[i]]
assert len(kept)==146 and [i for i in range(337) if new[i]!=base[i]]==extra
for i in kept+extra:
    f=z[i]['body']
    assert f['paired'] and f['solids']==f['shells']==1 and z[i]['raw']['fidelity']=='Analytic'
    y=new[i]['direct']
    assert y['valid'] and y['solids']==y['shells']==1 and y['bounds']<1e-5 and y['volume']<1e-6
    ref=controls[tuple(programs[i]['theta'])]
    for k in ['48','128']:
        h=new[i][k]
        assert h['step']==y
        m=h['mesh']
        assert m['paired'] and m['caps'] and m['euler']==2 and m['min_area']>0 and m['local_volume']>0 and m['volume']>0
        if i in extra:
            assert f['history']=='Ok(false)' and h['motion'] is None and h['zero']==[0.]*4
            assert abs(m['local_volume']/ref['values'][0]-1)<2e-5
for name,ii in [('kept',kept),('added',extra)]:
    o[name]=dict(imports=len(ii)*3,properties=stats(new[i]['direct']['properties'] for i in ii),
        **worst([new[i]['direct'] for i in ii],'volume bounds'),
        mesh=max(abs(new[i][k]['mesh']['local_volume']/controls[tuple(programs[i]['theta'])]['values'][0]-1) for i in ii for k in ['48','128']))
near=rows('neighbor')
assert len(near)==48
assert all(r['valid'] and r['solids']==1 and r['same'] for r in near if 'build_error' not in r)
assert all(y==x for x,y in zip(rows('neighbor',old),near,strict=True) if 'build_error' not in x)
o['neighbor']=stats(x['properties'] for x in near if 'build_error' not in x)
rnd=rows('extra-new')
assert len(rnd)==48 and all('failure'in x for x in rows('extra-old'))
for x,y in zip(rows('extra-old'),rnd,strict=True):
    assert all(x[k]==y[k] for k in ['id','scale','x','k','order','delta','theta','split'])
    assert y['step']['valid'] and y['step']['same'] and y['step']['solids']==y['step']['shells']==1
    assert y['mesh']['paired'] and y['mesh']['volume']>0 and y['preflight']==None
    assert y['stats']['local_probe_steps']==y['stats']['full_fallback_params']==0
o['random']=stats(x['step']['peak'] for x in rnd)
o['random'].update(max_volume=max(x['step']['errors'][0] for x in rnd))
r=rows('probes')
assert len(r)==32 and len(set((x['id'],x['n'],x['keep']) for x in r))==32
rr=rows('rates-read')
assert ids(rr)==extra and all(v['flat']==dict(Ok=1) and not v['skipped'] for v in rr)
for i in extra:assert len(set(x['sha'] for x in r if int(x['id'])==i))==1
for v in r:
    assert v['preflight']==None and v['inv']['peak']==new[int(v['id'])]['direct']['properties']
    if v['keep']:
        assert v['stats']['full_fallback_params']==v['stats']['local_probe_steps']==0
        assert all(x==v['motion']['rate'] for x in v['probes'])
        assert 'failure' in v['body']['signed']
    else:
        assert all('failure' in x for x in v['probes'])
grad=[x for x in r if x['keep']]
o['retained']=dict(world=stats(x['world']['peak'] for x in grad[::2]),motion=worst([x['motion'] for x in grad],'roots rate adjoint'),
        body=worst([x['body'] for x in grad],'values jac vol vol_jac inertia inertia_jac'),
        reverse_refused=len(grad),no_history_forward_refused=3*(len(r)-len(grad)))
for dt in [1e-4,1e-5]:
    edits=[q for x in grad for q in x['motion']['edits'] if q['dt']==dt]
    assert len(edits)==64 and all(x['fresh']['same'] for x in edits)
    o['retained'][str(dt)]={k:worst([x[k] for x in edits],k+' normal') for k in ['fresh','frozen']}
rev=rows('reverse')
assert len(rev)==192
def why(x):
    if 'failure' in x:return 'closed_capture_required' if 'closed capture' in x['failure'] else 'build_failed'
    return 'refused' if isinstance(x['signed'],dict) else 'returned'
o['reverse']={k:dict(Counter(why(x) for x in rev if x['order']==k)) for k in ['before','after']}
o['reverse']['jac_vjp']=stats(x['signed'] for x in rev if why(x)=='returned')
assert all(x['order']=='before' and x['radii']>0 for x in rev if why(x)=='refused')
assert all(why(x)!='returned' for x in rev if x['order']=='before' and x['radii']>0)
rr=rows('split-rate')
assert len(rr)==96 and all(x['layout'] for x in rr)
o['rotation']={}
for name,f in [('local',lambda x:x['x']==0.),('moved_first',lambda x:x['place']=='before' and x['x']!=0.),('moved_last',lambda x:x['place']=='after')]:
    seq=list(filter(f,rr))
    assert len(seq)==32
    o['rotation'][name]=dict(n=len(seq),count=sum(bool(x['outliers']) for x in seq),peak=max(x['err'] for x in seq),ids=sorted(set(x['id'] for x in seq if x['outliers'])))
cost=rows('cost')
assert ids(cost)==sorted(extra+kept)
o['cost']={}
for group,ii in [('kept',kept),('added',extra)]:
    values=[]
    for y in cost:
        if int(y['id']) not in ii:continue
        assert (y['sha'][0]==y['sha'][1])==(group=='kept') and (y['sha'][0]=='refused')==(group=='added')
        assert len(y['ns'][0])==len(y['ns'][1])==11
        values.append([median(n)/1000 for n in y['ns']])
    o['cost'][group]=dict(old_us=median(x for x,y in values),new_us=median(y for x,y in values),ratio=median(y/x for x,y in values))
print(json.dumps(o,indent=2,sort_keys=True))
