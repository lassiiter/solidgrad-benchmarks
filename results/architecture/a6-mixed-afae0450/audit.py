"""Recompute v1.141 outcomes and directed slot intervals from archived rows."""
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
            if v>u:arc.append([v,u])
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
inputs=rows('input')
before,after,history=map(rows,['before','after','native'])
trace=gzip.open(d/'trace.txt.gz','rt').read().split('begin ')[1:]
assert len(trace)==len(inputs)==len(history)==len(set(x['id'] for x in inputs))==96
assert len(before)==len(after)==192
assert Counter(x['group'] for x in inputs)=={'arc':16,'mixed':32,'line':16,'junction':32}
out={}
controls={tuple(r['theta']):r for r in rows('control')}
assert len(controls)==24
control=peak(list(controls.values()),'quad quad_jac')
for name in ['original','exchange']:
    for r in controls.values():
        x=r[name]
        shape(x)
        for k,v in [('bounds',[0,0,0,20,15,10]),('values',r['values']),('mouth',r['mouth'])]:
            key=name+'_'+k
            control[key]=max(control.get(key,0.),error(x[k],v))
out['oracle']=verify(control)
fraction=[]
work=Counter()
for i,(case,h,text) in enumerate(zip(inputs,history,trace)):
    g=case['group']
    assert case['id']==h['id']==text.splitlines()[0]
    report=[l.split() for l in text.splitlines() if l.startswith('report ')]
    assert len(report)==1
    assert ('wire stock ' in text)==(g!='arc')
    if g=='mixed':work['open_'+report[0][1]]+=1
    if g=='junction':
        assert ('failure' in h)==(case['k']==1)
        if 'failure' not in h:assert h['no_history']=='UnsupportedCut'
    else:
        fraction.append(intervals(case,h,controls[tuple(case['theta'])]))
        for label in ['rates','mesh','shared']:
            w=h[label]
            assert sum(w[k] for k in ['full_builds','built_nodes','local_probes','output_probes','surface_comparisons'])==0
        assert h['shared']['graph_reverse']==list(range(h['node'],-1,-1))
        assert h['shared']['moment_columns']==0 and h['shared']['scalar_reverse']>0
        assert h['rates']['slot_transfers']==8*h['faces'] and h['mesh']['slot_transfers']==5*h['faces']
    for j,n in enumerate([48,128]):
        a,b=before[2*i+j],after[2*i+j]
        assert (a['id'],a['n'])==(b['id'],b['n'])==(case['id'],n)
        assert ('failure' in a)==(g=='mixed' or case['k']==1)
        assert ('failure' in b)==(case['k']==1)
        if g in ('arc','junction'):assert a==b
        for r in [a,b]:
            if 'failure' in r:assert 'failure' in r['direct']
            else:
                check(r)
                shape(r['direct'])
                for k in ['direct','step']:verify(peak([r[k]],'bounds mouth values'))
        if g=='junction':continue
        assert isinstance(a.get('jac'),float)==(g=='arc')
        assert len(b['motion']['edits'])==2
out['intervals']=verify(dict(maximum=max(fraction)))
out['mixed_open_edges']=dict(work)
for g in ['arc','mixed','line','junction','regular']:
    def selected(label):return label!='junction' if g=='regular' else label==g
    sub=[x for x in after if selected(x['group'])]
    group=out[g]={'counts':{}}
    for tag,table in [('before',before),('after',after)]:
        picked=[x for x in table if selected(x['group'])]
        group['counts'][tag]={'total':len(picked),'built':sum('mesh' in x for x in picked),
                              'rates':sum(isinstance(x.get('jac'),float) for x in picked)}
    if g=='junction':continue
    group['direct']=verify(peak(sub,'values jac'))
    group['reverse']=verify(peak([x['reverse'] for x in sub],'rows signed'))
    group['motion']=verify(peak([x['motion'] for x in sub],'roots rates adjoint'))
    group['step']=verify(peak([x[k] for x in sub for k in ['step','direct']],'values bounds mouth'))
    for i,step in enumerate(['1e-6','1e-7']):
        pairs=[y for x in sub for y in x['motion']['edits'][i]]
        assert len(pairs)==4*len(sub) and all(y['layout'] for y in pairs)
        group[step]=dict(count=len(pairs),maxima=peak(pairs,'fresh frozen normal continuous'),
                         above={k:sum(p[k]>1e-6 for p in pairs) for k in 'fresh frozen normal continuous'.split()})
extra=rows('near')
assert len(extra)==48
for x in extra:
    assert not x['layout']
    for way in ['forward','back']:
        assert all(z['failure'].startswith('TopologyChanged') for z in x[way])
    for way in ['reset','again']:assert all(isinstance(z,int) for z in x[way])
sides=[x[k] for x in extra for k in ['before','after']]
for x in sides:check(x)
out['near']=dict(endpoints=len(sides),motion=verify(peak(sides,'motion')),
                 step=verify(peak([x['step'] for x in sides],'bounds mouth values')),
                 rates=verify(peak([x['rates'] for x in sides],'values jac reverse')))
events=rows('events')
live=[x for x in events if 'failure' not in x]
assert len(events)==64 and len(live)==32
for x in live:
    assert x['zero']==0
    for key in ['left','right']:
        side=x[key]
        assert not side['layout']
        for v in ['replay','normal','back']:assert 'failure' in side[v]
out['junction']['local_adjoint']=max(abs(x['forward']['signed']-x['backward']) for x in live)
for label in ['before','after']:
    clocks,heaps=rows(label+'-time'),rows(label+'-heap')
    assert len(clocks)==len(heaps)==96
    for x,h,c in zip(inputs,heaps,clocks):
        assert x['id']==h['id']==c['id'] and len(c['ns'])==11
        assert h['residual']==0 and h['ok']==c['ok']==(x['k']!=1 and (label=='after' or x['group']!='mixed'))
    bench=out[label]={}
    for group in ['arc','mixed','line','junction']:
        for ok in [True,False]:
            use=[i for i,x in enumerate(inputs) if x['group']==group and clocks[i]['ok']==ok]
            if use:
                bench[group+('_passed' if ok else '_failed')]=dict(count=len(use),us=median(median(clocks[i]['ns']) for i in use)/1000,bytes=median(heaps[i]['peak'] for i in use))
print(json.dumps(out,indent=2,allow_nan=False))
