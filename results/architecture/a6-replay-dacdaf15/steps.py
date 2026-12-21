"""Step refinement on all 16 fresh captures with an extra short arc."""
from pathlib import Path
import json,sys
import numpy as np
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,coords,trial
d=Path(__file__).parent

def refine(row):
    p=sg.Program.from_json(json.dumps(row['spec']))
    t=np.array(row['edit'])
    n=row['n']
    h=p.capture(t.tolist(),n)
    out=[]
    for k,e in enumerate(np.eye(4)):
        jac=coords(h.forward_velocities_bytes(k))
        samples=[]
        prev=None
        for step in [2e-7,1e-7,5e-8,2.5e-8,1.25e-8,6.25e-9]:
            c=[p.capture((t+sign*step*e).tolist(),n) for sign in (1,-1)]
            if not all(h.same_mesh_layout(i) for i in c):
                samples.append(dict(h=step,switch=True))
                prev=None
                continue
            a,b=[coords(x.vertices_f64_bytes()) for x in c]
            diff=(a-b)/(2*step)
            dense=abs(diff-jac)/np.maximum(1.,abs(jac))
            i,j=np.unravel_index(dense.argmax(),dense.shape)
            s=dict(h=step,error=error(diff,jac),i=int(i),j=int(j),position=coords(h.vertices_f64_bytes())[i].tolist(),
                   plus=a[i,j],minus=b[i,j],rate=jac[i,j],central=diff[i,j])
            if prev is not None:s['five']=error((4*diff-prev)/3,jac)
            samples.append(s)
            prev=diff
        out.append(samples)
    return dict(columns=out)

for x in map(json.loads,open(d/'edits.jsonl')):
    if x['split'] and x['gap']>=1e-5:
        result=trial(refine,x)
        print(json.dumps({k:x[k] for k in ('id','gap','n')}|result,allow_nan=False),flush=True)
