"""Edit from the exact junction through the finite coalescing region."""
import json, math, sys
from pathlib import Path
import numpy as np
import torch
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-wall-955e49f1')
from control import values
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error

def edit(p, base, n, theta):
    fresh=p.capture(theta,n)
    t=torch.tensor(theta,dtype=torch.float64)
    j=torch.autograd.functional.jacobian(values,t).numpy()
    v=fresh.plate_moments()+fresh.plate_inertia()
    jac=np.column_stack((fresh.plate_moments_jacobian(),fresh.plate_inertia_jacobian())).T
    out=dict(layout=base.same_mesh_layout(fresh),values=error(v,values(t)),jac=error(jac,j))
    for k,f in [('positions',base.evaluate_frozen_f64_bytes),('normals',base.evaluate_frozen_normals_f64_bytes)]:
        try:
            actual=np.frombuffer(f(theta),'d')
            target=np.frombuffer(fresh.vertices_f64_bytes() if k=='positions' else fresh.corner_normals_f64_bytes(),'d')
            out[k]=dict(size=len(actual),error=error(actual,target) if out['layout'] else None)
        except Exception as e:out[k]=repr(e)[:160]
    return out

for row in map(json.loads,open(Path(__file__).parent/'input.jsonl')):
    if row['gap']!=0:continue
    p=sg.Program.from_json(json.dumps(row['spec']))
    d=1-row['penetration']
    for n in (48,128):
        base=p.capture(row['theta'],n)
        for gap in [-2e-5,-1e-5,-7e-6,7e-6,1e-5,2e-5]:
            angle=math.acos(d-gap)
            t=[1.,6.,math.degrees(angle),10-d-3*math.cos(angle)]
            try:
                result=edit(p,base,n,t)
            except Exception as e:result=dict(failure=repr(e)[:360])
            print(json.dumps(dict(id=row['id'],split=row['split'],n=n,gap=gap,**result),allow_nan=False),flush=True)
