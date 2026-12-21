"""Recompute all single-side checks from the archived rows, including refusals."""
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

root = Path(__file__).parent
wall = root.parent/'a6-wall-955e49f1'
if not wall.exists():
    wall = Path('../solidgrad-benchmarks/results/architecture/a6-wall-955e49f1')


def read(name):
    return list(map(json.loads, (root/(name+'.jsonl')).read_text().splitlines()))


def describe(values):
    v = np.asarray(values)
    assert np.isfinite(v).all()
    return dict(count=len(v),median=float(np.median(v)),p95=float(np.percentile(v,95)),max=float(v.max()))


def run():
    baseline = json.load(open(wall/'summary.json'))
    cross = {r['id']: r['expected'] for r in baseline['details']}
    rows = read('after')
    native = read('native')
    assert len(native)==len(set(r['id'] for r in native))==176
    assert len(rows)==352 and len(cross)==48
    failed = []
    counts = Counter()
    err = defaultdict(list)
    costs = defaultdict(list)
    differences = defaultdict(list)
    for i,(n,tm,heap) in enumerate(zip(native, read('time'), read('heap'),strict=True)):
        tag = n['id']
        assert tag==tm['id']==heap['id'] and heap['residual']==0
        left,right = rows[2*i:2*i+2]
        assert (left['id'],right['id'],left['n'],right['n'])==(tag,tag,48,128)
        ok = 'failure' not in n
        assert ok == heap['ok'] == tm['ok']
        kind = 'cross' if tag in cross else 'enclosed' if ok else 'near'
        group = ('original_' if i<128 else 'rotated_')+kind
        counts[group] += 1
        costs[group].append([np.median(tm['ns'])/1000,heap['peak']])
        if not ok:
            assert kind=='near' and all('uncertified' in r['failure'] for r in (n,left,right))
            failed.append(tag)
            continue
        for stage in ('rates','mesh','shared'):
            assert all(n[stage][key]==0 for key in ('full_builds','built_nodes','local_probes','output_probes','surface_comparisons'))
        assert n['rates']['slot_transfers']==8*n['faces']
        assert n['mesh']['slot_transfers']==5*n['faces']
        assert n['shared']['graph_reverse']==list(range(n['node'],-1,-1))
        assert not n['shared']['moment_columns'] and n['shared']['scalar_reverse']>0
        if kind=='cross':
            pieces = n['intervals']
            assert n['faces']==len(pieces)+2 and len({v[2] for v in pieces})==len(pieces)
            parents = defaultdict(list)
            for src,key,out,(a,b) in pieces:
                assert (a<b)==(src=='Stock') and 0<=min(a,b)<max(a,b)<=1
                parents[src,key].append(sorted((a,b)))
            for (src,key),spans in parents.items():
                spans.sort()
                assert all(x[1]<y[0] for x,y in zip(spans,spans[1:]))
            strips, = [sorted(v) for (s,_),v in parents.items() if s=='Stock' and len(v)==2]
            assert strips[0][0]==0 and strips[1][1]==1
            err['stock_interval_mm'].append(max(abs(u*15-y) for u,y in zip(
                [strips[0][1],strips[1][0]],cross[tag],strict=True)))
        else:
            assert not n['intervals']
        for r in (left,right):
            assert r['built'] and 'failure' not in r
            m=r['mesh']
            assert m['paired'] and m['volume']>0 and m['min_area']>0
            assert r['stats']['local_probe_steps']==r['stats']['full_fallback_params']==0
            if 'errors' in r:
                for k,v in r['errors'].items():
                    err[k].append(v)
                for src in ('step','direct'):
                    e=r[src]
                    assert e['valid'] and e['solids']==1
                    for k in ('bounds','mouth','values'):
                        err['step_'+k].append(e[k])
            if kind=='cross':
                assert 'errors' in r
                motion=r['motion']
                for k in ('rates','roots','adjoint'):
                    err['mesh_'+k].append(motion[k])
                for step,dirs in zip(['1e-6','1e-7'],motion['edits'],strict=True):
                    assert len(dirs)==4
                    for edit in dirs:
                        assert edit['layout']
                        for k in ['normal','fresh','frozen','continuous']:
                            differences[k+'_'+step].append(edit[k])
    assert counts==dict(original_cross=16,rotated_cross=32,original_enclosed=72,
                        rotated_enclosed=16,original_near=40)
    assert all(max(v)<=1e-8 for v in err.values())
    assert len(err['step_values'])==320 and len(err['jac'])==160
    neighbors = read('neighbors')
    assert len(neighbors)==48
    for r in neighbors:
        assert r['valid'] and r['solids']==1
        assert r['stats']['local_probe_steps']==r['stats']['full_fallback_params']==0
        for k in ['step','rates','adjoint','value']:
            assert r[k]<1e-8
            err['neighbor_'+k].append(r[k])
    replay=read('wall')
    orig= list(map(json.loads,(wall/'baseline.jsonl').read_text().splitlines()))
    assert len(replay)==128 and sum(bool(r.get('passed')) for r in replay)==88
    for r,s in zip(replay,orig,strict=True):
        assert (r['id'],r['order'])==(s['id'],s['order'])
        if s.get('passed') or 'uncertified' in s.get('reason',''):
            assert r==s
        else:
            assert r['passed'] and r['valid'] and r['solids']==1
    return dict(counts=counts,unresolved=failed,errors={k:describe(v) for k,v in err.items()},
                fresh_checks={k:dict(describe(v),above_1e_6=sum(x>1e-6 for x in v)) for k,v in differences.items()},
                cost={k:dict(before=baseline['cost'][k]['median_us_and_peak_bytes'],
                             after=np.median(v,axis=0).tolist(),p95=np.percentile(v,95,axis=0).tolist())
                      for k,v in costs.items()})


if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True,allow_nan=False))
