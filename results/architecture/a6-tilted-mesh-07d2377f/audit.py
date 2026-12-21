"""Offline reduction. Retain the independent rotation misses and closure recoveries."""
from pathlib import Path
from statistics import median
import gzip,json
d=Path(__file__).parent
def rows(name):
    p=d/(name+'.jsonl')
    with p.open() if p.exists() else gzip.open(str(p)+'.gz','rt') as f:return list(map(json.loads,f))
def stats(v):
    v=list(v)
    return dict(n=len(v),median=median(v),peak=max(v))
out={}
old,new=map(rows,['baseline','candidate'])
assert len(old)==len(new)==192
assert len({(x['i'],x['group'],x['form'],x['n']) for x in new})==192
for r,s in zip(old,new):
    assert r['local']==s['local']
    assert all(r[k]==s[k] for k in ['group','n','theta','i','form','offset'])
    if not r['placed']['bad']:assert r==s
    else:assert 'closed' in r['placed']['inertia']['failure']
    a,b=s['local'],s['placed']
    for key in ('shared','signature','inertia'):assert a[key]==b[key]
    assert b['signature']==r['placed']['signature']
    assert a['inertia']['transpose']<1e-8
    for x in (a,b):
        assert x['bad']==x['duplicates']==0 and x['area']>0 and x['signed']>0
        assert x['euler']==(0 if s['form']=='cut' else 2)
        assert x['residual']<1e-7
        assert x['motion']['check'] is None and len(x['motion']['edits'])==4
        uses=list(x['shared'].values())
        assert uses.count(s['n']//2)==4 and uses.count(1)==(20 if s['form']=='cut' else 8)
        if s['n']==48:
            t=x['step']
            assert t['valid'] and t['solids']==t['shells']==1 and t['volume']<1e-8
    if s['n']==48:assert b['step']==r['placed']['step']
    assert abs(a['signed']-b['signed'])<1e-8*a['signed']
for label in ['original','additional']:
    for n in [48,128]:
        subset=lambda r:[x for x in r if x['group']==label and x['n']==n]
        p,q=map(subset,[old,new])
        assert len(p)==len(q)==48
        out[label+str(n)]=dict(pairs=len(q),old_open=sum(x['placed']['bad']>0 for x in p),old_single=sum(x['placed']['bad'] for x in p),same_layout=sum(x['placed']['layout']==x['local']['layout'] for x in q),volume_gap=max(abs(x['placed']['signed']/x['local']['signed']-1) for x in q),relative_chord_volume={k:max(x['placed']['volume'] for x in q if x['form']==k) for k in ['cut','prism']},max_surface_mm=max(x['placed']['residual'] for x in q))
assert out['original48']['old_single']==670
out['checked']=dict(positive_closed=2*len(new),exact_inertia_pairs=len(new),transpose=max(x['placed']['inertia']['transpose'] for x in new),step=stats(x[k]['step']['volume'] for x in new if x['n']==48 for k in ['local','placed']),min_area=min(x[k]['area'] for x in new for k in ['local','placed']))
assert len(rows('shift-new'))==len(rows('mesh'))==48
assert all(x['exact'] and x['paired'] for x in rows('shift-new'))
assert all(x['local']['bad']==x['placed']['bad']==0 for x in rows('mesh'))
a,b=map(rows,['spin-before','spin'])
assert len(a)==len(b)==192
for x,y,z in zip(a,b,new):
    assert all(x[k]==y[k]==z[k] for k in ['group','i','n','form','offset'])
    assert x['local']==y['local'] and y['local']['jvp']['peak']<1e-8
    assert bool(x['placed']['jvp']['bad'])==bool(y['placed']['jvp']['bad'])
for k,v in [('parent',a),('kernel',b)]:
    out[k+'_spin']={form:dict(above_1e_minus_6=sum(x['placed']['jvp']['bad']>0 for x in v if x['form']==form),**stats(x['placed']['jvp']['peak'] for x in v if x['form']==form)) for form in ['cut','prism']}
    for place in ['local','placed']:
        out[k+'_'+place+'_fd']=[dict(rejected=sum('failure' in x[place]['fd'][i] for x in v),peak=max((x[place]['fd'][i]['peak'] for x in v if 'peak' in x[place]['fd'][i]),default=None)) for i in range(3)]
for place in ['local','placed']:
    out[place+'_same_plan']={key:stats(e[key] for x in new for e in x[place]['motion']['edits'].values()) for key in ['position','weighted']}
for r,s in zip(rows("seams-before"),rows("seams"),strict=True):
    assert s["triangles"]==r["triangles"] and not s["pairs"]
    assert len(r["pairs"])=={(0,48):22,(0,128):51,(6,48):4,(6,128):0}[r["i"],r["n"]]
original,reverse,study=map(rows,['original','reverse','study'])
assert len(original)==len(reverse)==192 and len(study)==216
recover=[];prior=[];failed=[]
for i,(u,v,w) in enumerate(zip(original,reverse,study)):
    if u!=v:
        assert 'closed' in u['failure'] and v['signed']<1e-8
        recover.append(i)
    elif 'failure' in u:
        assert 'CadBuildError' in u['failure']
        failed.append(i)
        continue
    else:prior.append(i)
    assert max(v['signed'],w['transpose'],w['signed'])<1e-8
assert list(map(len,[recover,prior,failed]))==[8,164,20]
for name,group in [('recovered',recover),('prior',prior),('variants',range(192,216))]:
    data=[study[i] for i in group]
    assert all(x['stats']['boolean_provenance_steps'] and not x['stats']['local_probe_steps'] and not x['stats']['full_fallback_params'] for x in data)
    out[name]={k:dict(missed=sum(x[k]>=1e-8 for x in data),**stats(x[k] for x in data)) for k in ['transpose','signed','reverse','jacobian','physical','forward']}
    assert out[name]['transpose']['missed']==out[name]['signed']['missed']==0
    if name!='prior':assert all(x['missed']==0 for x in out[name].values())
out['build_refusals']=len(failed)
rails=rows('rails')
assert len(rails)==192
axis=[]
for i,x in enumerate(rails):
    side='placed' if i%2 else 'local'
    assert x['i']==i and len(x['rails'])==2 and x['min']>0
    assert x['halfedges']==new[i]['local']['signature'][1]*2
    assert x['split']==(new[i]['form']=='cut')
    assert all(r['steps']==8 and r['len']==18 for r in x['rails'])
    for j,h in enumerate(x['heap']):
        k=i//2*2+j
        assert h['nodes']==new[k][side]['vertices'] and h['n']==new[k]['n']
        missing=any(min(r['axis_residual'])>=1e-9 for r in x['rails'])
        if missing:axis.append(b[k][side]['jvp']['bad']>0)
out['axis']=dict(missing=len(axis),spin_misses=sum(axis))
out['heap']={str(n):{key:stats(h[key] for x in rails for h in x['heap'] if h['n']==n) for key in ['live','peak']} for n in [48,128]}
costs=rows('costs')
assert len(costs)==192
out['time_us']={}
for i,x in enumerate(costs):
    assert all(x[k]==new[i][k] for k in ('i','form','group','n'))
    assert all(len(u)==11 for u in x['ns'])
for form in ['cut','prism']:
    for n in [48,128]:
        g=[x['ns'] for x in costs if x['form']==form and x['n']==n]
        out['time_us'][form+str(n)]={action:[stats(median(r[k] for r in x[j])/1000 for x in g) for j in [0,1]] for k,action in enumerate(['capture','spin'])}
print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
