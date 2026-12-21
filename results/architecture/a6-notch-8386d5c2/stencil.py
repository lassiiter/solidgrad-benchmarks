"""Explain the worst small-step continuous discrepancies with the same fresh measurements."""
import gzip
import json
from pathlib import Path
import numpy as np
from solidgrad import _solidgrad as sg

wall = Path('../solidgrad-benchmarks/results/architecture/a6-wall-955e49f1')
refs={tuple(r['theta']):r for r in map(json.loads, open(wall/'control.jsonl'))}


def verify(row, ref, grid):
    p = sg.Program.from_json(json.dumps(row['spec']))
    t = np.array(row['theta'])
    j = np.array(ref['jac'])
    result=[]
    for h in (1e-6,1e-7):
        edits = []
        for dt in np.eye(4)*h:
            sides = [p.capture((t+d).tolist(),grid) for d in (dt,-dt)]
            edits.append([s.plate_moments()+s.plate_inertia() for s in sides])
        a,b = np.transpose(edits,(1,2,0))
        rate = (a-b)/(2*h)
        err = abs(rate-j)/np.maximum(1.,abs(j))
        for k in range(4):
            i=int(err[:,k].argmax())
            result.append(dict(step=h,k=k,i=i,first=a[i,k],last=b[i,k],rate=rate[i,k],reference=j[i,k],
                               error=err[i,k], ulp_slope=np.spacing(abs(a[i,k]))/(2*h)))
    return result


for row in map(json.loads, gzip.open(wall/'input.jsonl.gz')):
    ref=refs.get(tuple(row['theta']))
    if ref and ref['mouth']:
        for grid in (48,128):
            print(json.dumps(dict(id=row['id'],n=grid,comparisons=verify(row,ref,grid)),allow_nan=False),flush=True)
