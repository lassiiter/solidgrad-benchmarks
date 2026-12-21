"""Recompute v1.142 outcomes and directed slot intervals from archived rows."""
import math, json, gzip
from collections import Counter,defaultdict
from statistics import median
from pathlib import Path
import numpy as np
d=Path(__file__).parent
def rows(f):
    p=d/(f+'.jsonl')
    with (open(p) if p.exists() else gzip.open(str(p)+'.gz','rt')) as stream:
        return list(map(json.loads,stream))
def error(a,b):
    a,b=np.asarray(a),np.asarray(b)
    assert a.shape==b.shape
    return float((abs(a-b)/np.maximum(1.,abs(b))).max())
def peak(rs,names):
    return {k:max(x[k] for x in rs) for k in names.split()}
def verify(x):
    assert max(x.values())<=1e-8,x
    return x
def shape(o):
    assert o['valid'] and o['solids']==1,o
def check(x):
    shape(x['step'])
    assert x['mesh']['paired'] and x['mesh']['min_area']>0 and x['mesh']['volume']>0
    assert x['stats']['local_probe_steps']==x['stats']['full_fallback_params']==0
def intervals(case,h,ref):
    r,l,a,x=case['theta']
    a=math.radians(a)
    c,s=math.cos(a),math.sin(a)
    beta=math.acos((10-x-l/2*c)/r)
    # Intersect each source interval in its authored CCW traversal,
    # then reverse for the material boundary and compare by source.
    n=2 if case['split'] else 1
    bottom,top=[min(1.,.5+(10-x+v*s)/(c*l)) for v in [-r,r]]
    expected={0:[[bottom,0]],n+1:[[1,1-top]]}
    expected.update({j:[[1,0]] for j in range(n+2,2*n+2)})
    for i in range(n):
        arc=[]
        start=-math.pi/2+i*math.pi/n
        for lo,hi in [(-math.pi/2,-a-beta),(-a+beta,math.pi/2)]:
            u,v=max(0.,(lo-start)*n/math.pi),min(1.,(hi-start)*n/math.pi)
            if v-u>1e-13:arc.append([v,u])
        expected[i+1]=arc
    actual=defaultdict(list)
    for side,parent,face,span,idx in h['intervals']:
        actual[side,idx].append(span)
    assert h['faces']==2+len(h['intervals'])
    assert sorted(h['discarded'])==sorted(j for j,e in expected.items() if not e)
    lo,hi=ref['mouth']
    stock={2:[[0,1]],3:[[0,1]],4:[[0,1]],5:[[0,lo/15],[hi/15,1]]}
    errors=[]
    for side,table in [('Stock',stock),('Tool',expected)]:
        for idx,v in table.items():
            if v: errors.append(error(sorted(actual.pop((side,idx))),sorted(v)))
    assert not actual
    return max(errors)
a=d.parent/'a6-mixed-afae0450'
if not a.exists():a=Path('../solidgrad-benchmarks/results/architecture/a6-mixed-afae0450')
def prior(name):
    p=a/(name+'.jsonl')
    with (open(p) if p.exists() else gzip.open(str(p)+'.gz','rt')) as stream:
        return list(map(json.loads,stream))
inputs=prior('input')
before=prior('after')
after=rows('after')
controls={tuple(x['theta']):x for x in prior('control')}
history=rows('native')
assert len(history)==len(inputs)==96 and len(after)==len(before)==192
report={}
fractions=[]
junction=[]
def refused(err):
    return 'slot support change' in str(err)
for i,(x,h) in enumerate(zip(inputs,history)):
    event=x['group']=='junction'
    assert x['id']==h['id'] and h['event']==event
    fractions.append(intervals(x,h,controls[tuple(x['theta'])]))
    for label in ['rates','mesh','shared']:
        w=h[label]
        assert sum(w[k] for k in ['full_builds','built_nodes','local_probes','output_probes','surface_comparisons'])==0
    assert h['shared']['graph_reverse']==list(range(h['node'],-1,-1))
    assert h['shared']['moment_columns']==0 and h['shared']['scalar_reverse']>0
    assert h['rates']['slot_transfers']==8*h['faces']
    assert h['mesh'].get('slot_transfers',0)==(0 if event else 5*h['faces'])
    if event:assert not any(h['mesh'].values())
    for j,n in enumerate([48,128]):
        b,y=before[2*i+j],after[2*i+j]
        assert (y['id'],y['n'])==(x['id'],n)==(b['id'],b['n'])
        if not event:
            assert y==b
            continue
        assert ('failure' in b)==(x['k']==1)
        check(y)
        shape(y['direct'])
        assert refused(y['mesh_rate'])
        junction.append(y)
assert len(junction)==64
report['exact']=dict(count=len(junction),interval_error=max(fractions),continuous=verify(peak(junction,'values jac')),
                     reverse=verify(peak([y['reverse'] for y in junction],'rows signed')),
                     step=verify(peak([y[k] for y in junction for k in ('direct','step')],'values bounds mouth')))
assert max(fractions)<1e-8
z0,z1=rows('motion-before'),rows('motion-after')
assert len(z0)==len(z1)==128
def key(z):return z['id'],z['n'],z['keep']
assert len(set(map(key,z1)))==128
for old,new in zip(z0,z1):
    assert key(old)==key(new)
    if new['k']==1:assert old['failed'].startswith('CadBuildError')
    else:
        assert old['preflight']==old['zero']==old['zero_normal']=='ok'
        assert all(not edit['layout'] for edit in old['edits'])
        if old['keep']:assert old['signed']==old['normals']==old['forwards'][3]=='ok'
    for label in ['preflight','signed','zero','normals','zero_normal']:assert refused(new[label])
    assert len(new['forwards'])==4 and all(map(refused,new['forwards']))
    assert new['reset']==['ok','ok'] and new['properties']==new['step']=='ok'
    assert (new['rates']=='ok')==new['keep']
    for e in new['edits']:
        assert all(refused(e[k]) for k in ['replay','normal','back','back_normal'])
report['motion']=dict(captures=len(z1),matching_layout=sum(e['layout'] for z in z1 for e in z['edits']),
                      refused_replays=sum(4*len(z['edits']) for z in z1))
limits=rows('limits')
assert len(limits)==len({(x['id'],x['n'],x['j'],x['sign']) for x in limits})==512
report['limits']=dict(count=len(limits),**verify(peak(limits,'native jac loss')),fd=max(x['fd'] for x in limits),
                      fd_gt_1e_8=sum(x['fd']>1e-8 for x in limits),fd_gt_1e_6=sum(x['fd']>1e-6 for x in limits))
extra=rows('additional')
assert len(extra)==128
for x in extra:
    assert x['mesh']['paired'] and x['mesh']['min_area']>0 and x['mesh']['volume']>0
    shape(x['step'])
    assert refused(x['preflight']) and refused(x['zero'])
    for side in x['sides']:assert refused(side['forward']) and refused(side['back'])
report['additional']=dict(count=len(extra),**verify(peak(extra,'values jac signed')),
    step=verify(peak([x['step'] for x in extra],'values mouth bounds')))
for tag,reader in [('before',prior),('after',rows)]:
    heaps,clocks=reader('after-heap'),reader('after-time')
    assert len(heaps)==len(clocks)==96
    ids=defaultdict(list)
    for i,(x,h,t) in enumerate(zip(inputs,heaps,clocks)):
        assert x['id']==h['id']==t['id'] and len(t['ns'])==11
        assert h['residual']==0 and h['ok']==t['ok']==(tag=='after' or x['k']!=1)
        ids[str(x['k']) if x['group']=='junction' else x['group']].append(i)
    report[tag]={g:dict(count=len(ix),peak_bytes=median(heaps[i]['peak'] for i in ix),
                        us=median(median(clocks[i]['ns']) for i in ix)/1000) for g,ix in ids.items()}
pilot,final=rows('pilot-band'),rows('band')
assert len(pilot)==len(final)==384
band=report['clearance']={}
for x,y in zip(pilot,final):
    assert (x['id'],x['delta'])==(y['id'],y['delta'])
    if abs(x['delta'])>1e-6:
        assert x==y and all(x[k]=='ok' for k in ['preflight','zero','motion','rate'])
    elif x['k']==1:assert x==y and 'failed' in x
    else:
        assert x['rate']==y['rate']!='ok' and x['vertices']==y['vertices']
        for k in ['preflight','zero','motion']:
            assert x[k]=='ok' and 'uncertified slot' in y[k]
old,new=rows('pilot-clearance'),rows('clearance')
assert len(old)==len(new)==160
for x,y in zip(old,new):
    for k in ['id','delta','mesh','step','stats']:assert x[k]==y[k]
    check(y)
    if abs(x['delta'])<1e-6:
        assert 'uncertified slot' in y['motion']['failure']
        for side in ['left','right']:
            assert not x[side]['layout'] and not y[side]['layout']
            assert 'uncertified slot' in y[side]['replay']['failure']
    else:assert x['motion']==y['motion']
for dx in sorted({abs(x['delta']) for x in final},reverse=True):
    xs=[x for x in final if abs(x['delta'])==dx]
    ys=[x for x in old if abs(x['delta'])==dx]
    group=band[str(dx)]=dict(count=len(xs),refused_build=sum('failed' in x for x in xs),
        refused_motion=sum('failed' not in x and x['motion']!='ok' for x in xs))
    if ys:
        group.update(checked=len(ys),pilot=peak([x['motion'] for x in ys],'root speed'),
                     above=sum(x['motion']['speed']>1e-8 for x in ys),
                     step=verify(peak([x['step'] for x in ys],'bounds mouth values')))
print(json.dumps(report,indent=2,allow_nan=False))
