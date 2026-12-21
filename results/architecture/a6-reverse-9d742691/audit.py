"""Run next to the published A6 reverse replay and sibling A6 evidence."""
from pathlib import Path
import json
import math
from statistics import median


d = Path(__file__).resolve().parent
slot = d.parent / 'a6-slot-81008313'


def read(path, count):
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    assert len(rows)==count
    return rows


def error(a,b):
    return max(abs(x-y)/max(abs(y),1.) for x,y in zip(a,b,strict=True))


def native(before, after):
    assert before['tag']==after['tag'] and before['jac']==after['jac']
    n = before['build']['work']['built_nodes']
    assert after['build']['work']==before['build']['work']
    assert after['build']['work']['full_builds']==1
    for phase in ['first','repeat']:
        w=after[phase]['work']
        assert w['graph_reverse']==list(reversed(range(n)))
        assert not any(v for k,v in w.items() if k not in ['graph_reverse','scalar_reverse'])
    jac = before['jac']
    def contract(weights):
        return [sum(v*w for v,w in zip(row,weights,strict=True)) for row in jac]
    unit = max(error(a,b) for a,b in zip(after['rows'],zip(*jac),strict=True))
    signed = error(after['gradient'],contract([.3,-.7,.4,-.2,.8,-.5]))
    ones = error(after['ones'],contract([1.]*6))
    assert max(unit,signed,ones)<1e-8
    return dict(unit=unit,signed=signed,ones=ones,
                columns=before['rate']['work']['moment_columns'],
                visits=before['rate']['work']['seed_nodes'], reverse=n,
                first_steps=after['first']['work'].get('scalar_reverse',0),
                cached_steps=after['repeat']['work'].get('scalar_reverse',0),
                old_peak=before['rate']['peak_bytes']-before['build']['live_bytes'],
                new_peak=after['first']['peak_bytes']-after['build']['live_bytes'],
                retained=after['first']['live_bytes']-after['build']['live_bytes'])


def compare():
    old = read(slot/'after.jsonl',216)
    new = read(d/'reverse.jsonl',216)
    rows = [native(a,b) for a,b in zip(old,new,strict=True)]
    return {k:[min(r[k] for r in rows),median(r[k] for r in rows),max(r[k] for r in rows)] for k in rows[0]}


def scale():
    out = {}
    for a,b,c in zip(read(d/'scale-baseline.jsonl',9),read(d/'scale-trace.jsonl',9),
                     read(d/'scale.jsonl',9),strict=True):
        assert c['tag']==b['tag'] and c['worst']<1e-8
        pairs = c['pairs']
        assert len(pairs)==30 and sum(r['reverse_first'] for r in pairs)==15
        row = native(a,b)
        for k in ['columns','reverse']:
            row[k+'_us']=[median(r[k][i] for r in pairs) for i in range(2)]
        out[c['tag']]=row
    return out


def observed():
    rows = read(d/'measure.jsonl',832)
    old = read(slot/'measure.jsonl',832)
    for a,b in zip(old,rows,strict=True):
        assert all(a[k]==b[k] for k in ['id','reuse','n','values','minimum'])
        assert all(math.isfinite(v) and v<1e-8 for v in b['errors'].values())
    maximum = {k:max(r['errors'][k] for r in rows if k in r['errors'])
               for k in ('values','jac','grad','adjoint','columns')}
    assert sum('columns' in r['errors'] for r in rows)==416
    return maximum


def diagnostics():
    checks = read(d/'reverse-checks.jsonl',252)
    fits = [c for c in checks if 'fit' in c]
    assert len(fits)==16
    for r in fits:
        last=r['fit'][-1]
        assert last['rank']==(4 if r['use_tensor'] else 2) and last['residual']<1e-11
        target = [1.3,5.7,25.+180*r['half'],.32]
        assert (max(abs(x-y) for x,y in zip(last['x'],target,strict=True))<1e-8)==r['use_tensor']
    far=[c for c in checks if 'shift' in c]
    assert len(far)==12 and [c['shift'] for c in far if 'failure' in c]==[1e8,1e8]
    edits=[c['differences'] for c in checks if 'differences' in c]
    assert len(edits)==208 and len([c for c in checks if 'slope' in c])==16
    fd={}
    for i,k in enumerate((1e-3,1e-4,1e-5)):
        assert all(e[i]['step']==k for e in edits)
        values=[e[i]['error'] for e in edits]
        fd[k]=dict(above=sum(v>1e-6 for v in values),maximum=max(values))
    return dict(fits=len(fits),offset_max=max(r['jac'] for r in far if 'jac' in r),fd=fd)


def pose():
    rows=read(d/'pose.jsonl',24)
    assert len({(r['split'],r['cut'],tuple(r['angles'])) for r in rows})==24
    assert all(max(r['rates'],r['value'])<1e-8 for r in rows)
    return dict(n=len(rows),rates=max(r['rates'] for r in rows),value=max(r['value'] for r in rows))


def wall():
    rows=read(d/'wall.jsonl',128)
    previous=read(slot/'wall.jsonl',128)
    for a,b in zip(previous,rows,strict=True):
        assert all(a.get(k)==b.get(k) for k in ('id','order','gap','built','error','reason','inertia'))
    accepted=[r for r in rows if r.get('built')]
    assert len(accepted)==72
    worst=max(r['rate_error'] for r in accepted)
    assert worst<1e-8
    return dict(accepted=len(accepted),refused=128-len(accepted),worst=worst)


def architecture():
    record=json.loads((d/'budgets.json').read_text())
    assert len(record['heap'])==10
    for ref,new in record['heap'].values():
        assert all(y<=x*1.25+16384 for x,y in zip(ref,new,strict=True))
    out={}
    for run,rows in record['timing'].items():
        raw=json.loads((d/(run+'.json')).read_text())
        assert raw.keys()==record['heap'].keys()
        checks=[]
        for key,item in raw.items():
            assert item['max_scaled_error'] < 1e-10
            pairs=item['pairs']
            assert len(pairs)==3
            for i in range(4 if key=='fillet_all' else 5):
                costs=[]
                for side in ('capture','recorded'):
                    assert all(len(pair[side])==15 for pair in pairs)
                    costs.append(median(median(r[i] for r in p[side]) for p in pairs))
                assert costs==rows['ms'][key][i]
                checks.append(costs[1]<=costs[0]*1.25+.05)
        out[run]=dict(within=sum(checks),count=len(checks),failures=rows['failed'])
    return out


if __name__=='__main__':
    print(json.dumps(dict(native=compare(),scale=scale(),observed=observed(),
                          diagnostics=diagnostics(),pose=pose(),wall=wall(),architecture=architecture()),
                     indent=2,allow_nan=False))
