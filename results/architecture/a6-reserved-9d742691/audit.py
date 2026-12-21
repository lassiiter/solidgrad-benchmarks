"""Reduce the first run without a SolidGrad build or a geometry library."""
import itertools
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "a6-inertia-d0023465"))
from formula import reference


def error(x, y):
    x, y = np.asarray(x), np.asarray(y)
    assert x.shape == y.shape and np.isfinite(x).all() and np.isfinite(y).all()
    return abs(x-y)/np.maximum(1., abs(y))


def bounds(s):
    if s['cut']:
        return [0., 0., 0., 20., 15., 10.]
    r, span = s['q']
    x = 10+s['shift']
    angle = math.radians(s['angle'])
    dx = r+span/2*abs(math.cos(angle))
    dy = r+span/2*abs(math.sin(angle))
    return [x-dx, 7.5-dy, -1., x+dx, 7.5+dy, 11.]


def eigenvalue(y):
    a, b, c, d, e, f = y
    return float(np.linalg.eigvalsh([[a,d,e], [d,b,f], [e,f,c]])[0])


def reduce_rows():
    lines = (here / "first.jsonl").read_text().splitlines()
    assert len(lines) == 96
    rng = random.Random(137218)
    weights = np.array([.3, -.7, .4, -.2, .8, -.5])
    groups = defaultdict(list)
    fd = defaultdict(list)
    minimum = math.inf
    ranks = Counter()
    for i, line in enumerate(lines):
        row = json.loads(line)
        assert row['id'] == i and '"failure"' not in line
        if i % 4 == 0:
            angle = rng.uniform(-80, 80)
            q = [rng.uniform(.6, 2.1), rng.uniform(2, 7)]
            shift = rng.uniform(-1.5, 1.5)
        s = row['spec']
        assert s == dict(placement=i//4, angle=angle, q=q, shift=shift,
                         cut=bool(i & 2), split=bool(i & 1))
        run = row['outcome']
        t = torch.tensor([*q, angle, shift], dtype=torch.float64)
        f = lambda u: reference(u, s['cut'])
        v = f(t).numpy()
        j = torch.autograd.functional.jacobian(f, t).numpy()
        np.testing.assert_allclose(v, run['target'], rtol=1e-14, atol=1e-14)
        np.testing.assert_allclose(j, run['rates'], rtol=1e-14, atol=1e-14)
        ranks[f'{np.linalg.matrix_rank(j[:4])},{np.linalg.matrix_rank(j)}'] += 1
        grad = weights @ j[4:]
        pairs = run['pairs']
        settings = itertools.product((48, 128), (False, True))
        for pair, (n, reuse) in zip(pairs, settings, strict=True):
            assert (pair['n'], pair['reuse']) == (n, reuse)
            p = pair['result']
            for mode in ('default', 'shared'):
                m = p[mode]
                low = eigenvalue(m['y'])
                minimum = min(minimum, low)
                groups[mode].append(dict(id=i, positive=low > 0.,
                    tensor=error(m['y'], v[4:]).max(),
                    jac=error(m['jac'], j[4:]).max(),
                    grad=error(m['grad'], grad).max(),
                    adjoint=error(m['grad'], weights @ m['jac']).max()))
            if reuse:
                h = p['handle']
                groups['handle'].append(dict(id=i, columns=error(np.transpose(h['columns']), j[4:]).max(),
                    signed=error(h['grad'], grad).max(), moments=error(h['moments'], v[:4]).max()))
        step = run['step']
        groups['import'].append(dict(id=i, valid=step['valid'], single=step['solids'] == 1,
                                     bounds=error(step['bounds'], bounds(s)).max()))
        for props, tol in zip(step['props'], (1e-10, 1e-12, 1e-14), strict=True):
            assert props['tol'] == tol and math.isfinite(props['achieved'])
            groups[str(tol)].append(dict(id=i, tensor=error(props['y'], v[4:]).max(),
                volume=error(props['volume'], v[0]).max(), center=error(props['center'], v[1:4]/v[0]).max()))
        for diff, h in zip(run['differences'], (1e-3, 1e-4, 1e-5), strict=True):
            edits = diff['edits']
            assert h == diff['step'] and len(edits) == 8
            y = np.asarray([e['y'] for e in edits])
            slopes = ((y[::2]-y[1::2])/(2*h)).T
            err = error(slopes, pairs[0]['result']['shared']['jac'])
            x, k = np.unravel_index(err.argmax(), err.shape)
            units = (y[2*k, x]-y[2*k+1, x])/math.ulp(y[2*k+1, x])
            zero = abs(j[x+4, k]) < 1e-12
            fd[str(h)].append(dict(id=i, peak=err.max(), worst=int(err.argmax()),
                units=float(abs(units)), near_zero=bool(zero),
                layout=sum(not e['same_layout'] for e in edits),
                counts=sum(e['counts'] != diff['counts'] for e in edits)))

    def summarize(rows):
        out = dict(count=len(rows), maxima={}, p95={}, failures={})
        for key in rows[0].keys() - {'id'}:
            vals = [r[key] for r in rows]
            if isinstance(vals[0], bool):
                fail = [r['id'] for r in rows if not r[key]]
            else:
                out['p95'][key] = float(np.percentile(vals, 95))
                out['maxima'][key] = float(max(vals))
                fail = [r['id'] for r in rows if r[key] > 1e-8]
            if fail:
                out['failures'][key] = fail
        return out

    results = {k:summarize(rows) for k, rows in groups.items()}
    differences = {}
    for h, rows in fd.items():
        bad = [r for r in rows if r['peak'] > 1e-6]
        differences[h] = dict(peak=float(max(r['peak'] for r in rows)),
            near_zero_units=Counter(str(r['units']) for r in bad if r['near_zero']),
            nonzero=[r['id'] for r in bad if not r['near_zero']],
            failures=[r['id'] for r in bad],
            worst_entries=Counter(str(divmod(r['worst'],4)) for r in bad),
            layout_changes=sum(r['layout'] for r in rows),
            count_changes=sum(r['counts'] for r in rows))
    required = ('default', 'shared', 'handle', 'import', '1e-14')
    return dict(programs=len(lines), minimum=minimum, ranks=ranks, results=results,
                differences=differences, passed=all(not results[k]['failures'] for k in required))


if __name__ == "__main__":
    print(json.dumps(reduce_rows(), sort_keys=True, indent=2, allow_nan=False))
