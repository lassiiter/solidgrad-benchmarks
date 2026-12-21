"""Audit the pre-sewing faces, final edge uses and independent controls."""
import gzip
import json
from pathlib import Path
from collections import Counter

import numpy as np
from flux import quadrature, implicit

root = Path(__file__).resolve().parent


def scaled(a, b):
    x, y = np.array(a), np.array(b)
    assert x.shape == y.shape and np.isfinite(x).all() and np.isfinite(y).all()
    return float(np.max(abs(x-y)/np.maximum(1.,abs(y)), initial=0.))


def controls():
    rows = {}
    errors = {}
    for line in open(root/'control.jsonl'):
        r = json.loads(line)
        assert 'failure' not in r
        key = tuple(r['theta'])
        assert key not in rows
        rows[key] = r
        for source in ('original', 'exchange'):
            p = r[source]
            assert p['valid'] and p['solids'] == 1
            for k, ref in [('values', r['values']), ('mouth', r['mouth']),
                           ('bounds', [0.,0.,0.,20.,15.,10.])]:
                name = source+'_'+k
                errors[name] = max(errors.get(name,0.), scaled(p[k],ref))
        errors['quadrature'] = max(errors.get('quadrature',0.), scaled(quadrature(r),r['jac']))
        errors['mouth_motion'] = max(errors.get('mouth_motion',0.), scaled(implicit(r),r['motion']))
        errors['flux'] = max(errors.get('flux',0.), scaled(r['jac'][0],r['flux']))
    assert len(rows) == 20 and sum(bool(v['mouth']) for v in rows.values()) == 12
    assert max(errors.values()) < 1e-8
    return rows, errors


def trace():
    with gzip.open(root/'trace.txt.gz', 'rt') as f:
        for line in f:
            tag, rest = line.rstrip().split(' ',1)
            if tag == 'begin':
                row = dict(id=rest, wires=[], splits=[])
            elif tag == 'outside':
                row['outside'] = float(rest.split()[0])
            elif tag == 'wire':
                stage, key, surf, kind, keep, index, points = rest.split(' ',6)
                row['wires'].append((stage, key, int(surf), kind, keep=='true', json.loads(points)))
            elif tag == 'split':
                source, key, coords = rest.split(' ',2)
                row['splits'].append((source,key,json.loads(coords)))
            elif tag == 'report':
                opened, overused, missed, paired, faces = rest.split()
                row.update(open=int(opened), overused=int(overused), faces=int(faces),
                           paired=paired=='true', missed=missed=='true')
            elif tag == 'end':
                row['status'] = rest
                yield row
            else:
                raise ValueError(line)


def edges(row, name):
    for stage, key, surf, kind, keep, pts in row['wires']:
        if stage == name and (keep or name == 'sewn'):
            for a, b in zip(pts,pts[1:]+pts[:1]):
                if abs(a[0]-20)<1e-8 and abs(b[0]-20)<1e-8:
                    yield surf, kind, a, b


def spans(row, stage, surface, z):
    return sorted([sorted([a[1], b[1]]) for s,kind,a,b in edges(row,stage)
                   if s == surface and abs(a[2]-z)<1e-8 and abs(b[2]-z)<1e-8])


def disagreement(a,b):
    stations = sorted(set(x for span in a+b for x in span))
    def present(mid, spans):
        return any(u < mid < v for u,v in spans)
    return sum(y-x for x,y in zip(stations,stations[1:])
               if present((x+y)/2,a) != present((x+y)/2,b))


def diagnose(row, ref):
    mouth = ref['mouth']
    assert row['outside'] < -1e-6 and len(mouth) == 2
    wall_keys = [key for stage,key,_,_,_,pts in row['wires'] if stage=='stock'
                 and all(abs(p[0]-20)<1e-8 for p in pts)]
    assert len(wall_keys) == 1
    roots = sorted({y for source,key,(x,y,z,u,v,w) in row['splits']
                    if source=='stock' and key in wall_keys and abs(w-z)>9.99})
    kept = [(s, a[1]) for s,kind,a,b in edges(row,'tool_pieces')
            if kind=='Cylinder' and abs(b[2]-a[2])>9.99]
    uses = Counter(round(a[1],7) for _,kind,a,b in edges(row,'sewn') if abs(b[2]-a[2])>9.99)
    delta = {}
    for stage in ('stock_pieces','sewn'):
        delta[stage] = [disagreement(spans(row,stage,i,z), spans(row,stage,5,z))
                        for i,z in enumerate((0.,10.))]
    return dict(id=row['id'], roots=roots, expected=mouth, tool=sorted(kept),
                uses=[uses[round(y,7)] for y in mouth], unmatched_mm=delta,
                open=row['open'], overused=row['overused'])


def main():
    refs, errors = controls()
    hist = [json.loads(x) for x in open(root/'baseline.jsonl')]
    assert len(hist)==128 and sum(r.get('passed',False) for r in hist)==72
    cases = list(trace())
    assert len(cases)==len(set(c['id'] for c in cases))==176
    failures = Counter()
    time = [json.loads(l) for l in open(root/'time.jsonl')]
    heap = [json.loads(l) for l in open(root/'heap.jsonl')]
    assert len(time) == len(heap) == len(cases)
    stats = {}
    details = []
    names = {'ok':'ok', 'uncertified':'uncertified','nonmanifold':'generator',
             'open boundary':'open','WatertightnessSwap':'degraded'}
    with gzip.open(root/'input.jsonl.gz','rt') as f:
        for i,(row,line) in enumerate(zip(cases,f,strict=True)):
            c = json.loads(line)
            assert row['id']==c['id']
            if i<128:
                h = hist[i]
                assert row['id']==h['id']+'-'+h['order']
                assert row['status']==h.get('reason','ok')
            status, = [v for k,v in names.items() if k in row['status']]
            ref = refs.get(tuple(c['theta']))
            group = 'original' if i<128 else 'rotated'
            assert row['id']==time[i]['id']==heap[i]['id']
            assert (status=='ok')==time[i]['ok']==heap[i]['ok']
            assert len(time[i]['ns'])==11
            label = 'cross' if ref and ref['mouth'] else 'enclosed' if status=='ok' else 'near'
            stats.setdefault(group+'_'+label, []).append([np.median(time[i]['ns'])/1000,heap[i]['peak']])
            failures[group+'_'+status] += 1
            if ref and ref['mouth']:
                details.append(diagnose(row,ref))
            elif ref:
                assert status=='ok' and row['paired'] and not row['open'] and not row['overused']
    assert len(details)==48
    results = {}
    for start,stop,group in [(0,16,'original'),(16,48,'rotated')]:
        sample = details[start:stop]
        results[group] = dict(count=len(sample),
            stock_roots_cover_both=sum(
                max(min(abs(y-q) for q in r['roots']) for y in r['expected'])<1e-8 and
                max(min(abs(y-q) for y in r['expected']) for q in r['roots'])<1e-8 for r in sample),
            two_distinct_stock_values=sum(scaled(r['roots'],r['expected'])<1e-8
                                    for r in sample if len(r['roots'])==2),
            correct_tool_roots=sum(scaled(sorted(y for s,y in r['tool']),r['expected'])<1e-8
                                    for r in sample if len(r['tool'])==2),
            uses=Counter(str(r['uses']) for r in sample),
            mismatch_both_caps={stage:sum(min(r['unmatched_mm'][stage])>1e-8 for r in sample)
                                for stage in ('stock_pieces','sewn')})
    cost = {k:dict(count=len(v),median_us_and_peak_bytes=np.median(v,axis=0).tolist(),
                   p95_us_and_peak_bytes=np.percentile(v,95,axis=0).tolist()) for k,v in stats.items()}
    return dict(status=failures,cost=cost,max_abs_residual=max(abs(h['residual']) for h in heap), reference_maxima=errors, crossings=results, details=details)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True,allow_nan=False,indent=2))
