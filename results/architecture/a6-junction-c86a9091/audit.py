"""Recompute junction results from all saved observations, with NumPy."""
from collections import Counter, defaultdict
import gzip, json, math
from pathlib import Path
import numpy as np

d = Path(__file__).parent
def rows(name):
    if name=='input' and (d/'input.jsonl.gz').exists():
        with gzip.open(d/'input.jsonl.gz') as f:
            return list(map(json.loads,f))
    if name=='baseline' and not (d/'baseline.jsonl').exists():
        return list(map(json.loads,(d.parent/'a6-notch-8386d5c2/junction.jsonl').read_text().splitlines()))
    return list(map(json.loads,(d/(name+'.jsonl')).read_text().splitlines()))

def error(x,y):
    return float(np.max(np.abs(np.subtract(x,y))/np.maximum(1,np.abs(y))))

def describe(samples):
    assert np.isfinite(samples).all()
    return dict(count=len(samples),median=float(np.median(samples)),
                p95=float(np.percentile(samples,95)),maximum=float(max(samples)))

def run():
    controls={tuple(r['theta']):r for r in rows('control')}
    assert len(controls)==10
    source=rows('input')
    results=rows('results')
    assert len(source)==40 and len(results)==80
    err=defaultdict(list)
    fd=defaultdict(list)
    costs=defaultdict(list)
    counts=Counter()
    for r in controls.values():
        err['flux'].append(error(r['flux'],r['jac'][0]))
        for k in ('original','exchange'):
            x=r[k]
            assert x['valid'] and x['solids']==1
            for q in ('mouth','values'):
                err['occt_'+q].append(error(x[q],r[q]))
    series=['baseline','after','before-native','native','before-time','time','before-heap','heap']
    for i,(x,a,b,old,h,t0,t1,m0,m1) in enumerate(zip(source,*map(rows,series),strict=True)):
        assert all(y['id']==x['id'] for y in (old,h,t0,t1,m0,m1))
        assert a['spec']==b['spec'] and a['gap']==b['gap']==x['gap'] and b['built']
        split=x['split']
        ok=not split or abs(x['gap'])>1e-6
        assert a['built']==ok==t0['ok']==m0['ok']==('failure' not in old)
        assert m0['residual']==m1['residual']==0 and m1['ok'] and t1['ok']
        label=('whole' if not split else 'split_control' if ok else 'split_repaired')
        counts[label]+=1
        for stage,t,m in [('before',t0,m0),('after',t1,m1)]:
            assert len(t['ns'])==11
            costs[label+'_'+stage].append([np.median(t['ns'])/1000,m['peak']])
        ref=controls[tuple(x['theta'])]
        err['volume'].append(error(b['volume'],ref['values'][0]))
        err['shift'].append(error(b['dx'],ref['flux'][3]))
        for stage in ('rates','mesh','shared'):
            assert all(h[stage][k]==0 for k in ('full_builds','built_nodes','local_probes','output_probes','surface_comparisons'))
        assert h['rates']['slot_transfers']==8*h['faces']
        assert h['mesh']['slot_transfers']==5*h['faces']
        assert h['shared']['graph_reverse']==list(range(h['node'],-1,-1))
        assert not h['shared']['moment_columns'] and h['shared']['scalar_reverse']>0
        intervals=h['intervals']
        assert len(set(r[2] for r in intervals))==h['faces']-2
        extra=int(split and x['gap']>0)
        assert len(intervals)==h['faces']-2+extra
        by_source=defaultdict(list)
        total=0
        for src,key,out,(u,v) in intervals:
            assert (v>u)==(src=='Stock') and 0<=min(u,v)<max(u,v)<=1
            by_source[src,key].append(sorted((u,v)))
            if src=='Tool':
                total+=u-v
        for spans in by_source.values():
            spans.sort()
            assert all(p[1]<q[0] for p,q in zip(spans,spans[1:]))
        strips,=[v for (s,k),v in by_source.items() if s=='Stock' and len(v)==2]
        err['interval_mm'].append(max(abs(15*u-y) for u,y in zip([strips[0][1],strips[1][0]],ref['mouth'],strict=True)))
        # Two complete lines plus 2pi minus the clipped sector.
        angle=(total-2)*math.pi/(2 if split else 1)
        err['angle_rad'].append(abs(angle-2*(math.pi-math.acos(1-x['penetration']))))
        for r,n in zip(results[2*i:2*i+2],(48,128),strict=True):
            assert r['built'] and r['id']==x['id'] and r['n']==n
            assert r['mesh']['paired'] and r['mesh']['min_area']>0 and r['mesh']['volume']>0
            assert r['stats']['local_probe_steps']==r['stats']['full_fallback_params']==0
            for k,v in r['errors'].items():err[k].append(v)
            for k in ('step','direct'):
                assert r[k]['valid'] and r[k]['solids']==1
                for m in ('bounds','mouth','values'):err['step_'+m].append(r[k][m])
            for k in ('roots','rates','adjoint'):err['mesh_'+k].append(r['motion'][k])
            for size,edits in zip(('1e-6','1e-7'),r['motion']['edits'],strict=True):
                assert len(edits)==4
                for item in edits:
                    assert item['layout']
                    for k in ('fresh','frozen','normal','continuous'):fd[k+'_'+size].append(item[k])
    assert counts==dict(whole=20,split_repaired=12,split_control=8)
    assert len(rows('adjacent'))==40
    for a in rows('adjacent'):
        assert a['solids']==1 and a['valid']
        assert a['stats']['local_probe_steps']==a['stats']['full_fallback_params']==0
        for k in ('step','value','rates','adjoint'):err['adjacent_'+k].append(a[k])
    events=Counter()
    assert len(rows('expanded'))==96
    for x in rows('expanded'):
        for k in ('values','jac'):err['wide_'+k].append(x[k])
        status=[]
        for k in ('positions','normals'):
            if isinstance(x[k],dict):
                assert x['layout']
                err['wide_'+k].append(x[k]['error'])
                status.append('replayed')
            elif x[k].startswith('TopologyChangedError'):
                assert not x['layout']
                status.append('topology')
            else:
                assert 'matching tolerance' in x[k]
                status.append('distance')
        assert status[0]==status[1]
        events[('split' if x['split'] else 'whole')+('_stable_' if x['layout'] else '_switch_')+status[0]]+=1
    assert all(max(v)<=1e-8 for v in err.values())
    w=d.parent/'a6-notch-8386d5c2'
    if not w.exists():w=Path('../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
    def previous(name):return list(map(json.loads,(w/(name+'.jsonl')).read_text().splitlines()))
    oldcost=defaultdict(list)
    for r,t0,h0,t,h in zip(previous('native'),previous('time'),previous('heap'),rows('wall-time'),rows('wall-heap'),strict=True):
        assert r['id']==t0['id']==t['id']==h0['id']==h['id']
        assert t0['ok']==t['ok']==h0['ok']==h['ok'] and h['residual']==0
        name='near' if not t['ok'] else 'exit' if r['intervals'] else 'enclosed'
        oldcost[name].append([np.median(t0['ns'])/1000,h0['peak'],np.median(t['ns'])/1000,h['peak']])
    regression_cost={k:dict(count=len(v),before_after_us_bytes=np.median(v,axis=0).tolist()) for k,v in oldcost.items()}
    return dict(controls=regression_cost,counts=counts,wide_edits=events,errors={k:describe(v) for k,v in err.items()},
                finite_differences={k:dict(describe(v),above_1e_6=sum(z>1e-6 for z in v)) for k,v in fd.items()},
                cost={k:dict(us=describe([u for u,_ in v]),peak_bytes=describe([b for _,b in v])) for k,v in costs.items()})

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True,allow_nan=False))
