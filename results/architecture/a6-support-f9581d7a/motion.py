"""Probe mesh acceptance independently of whether continuous properties exist."""
import json,gzip,numpy as np,sys
from pathlib import Path
from solidgrad import _solidgrad as sg
b=Path('../solidgrad-benchmarks/results/architecture')
a=b/'a6-mixed-afae0450'
def check(f,*args,**kw):
    try:
        f(*args,**kw)
        return 'ok'
    except Exception as e:return type(e).__name__+': '+str(e)[:124]
def run(x,n,keep):
    t=x['theta']
    p=sg.Program.from_json(json.dumps(x['spec']))
    try:h=p.capture(t,n,retain_for_grad=keep)
    except Exception as e:return dict(failed=type(e).__name__+': '+str(e)[:124])
    v=h.vertices_f64_bytes()
    nn=h.corner_normals_f64_bytes()
    z=bytes(len(v))
    weights=lambda b: np.cos(.31*np.arange(len(b)//8)).tobytes()
    row=dict(vertices=len(v)//24,preflight=check(getattr(h,'check_mesh_motion',h.check_bore_seam_motion)),
             forwards=[check(h.forward_velocities_bytes,j) for j in range(len(t))],
             zero=check(h.backward_bytes,z),signed=check(h.backward_bytes,weights(v)),
             normals=check(h.backward_with_normals_bytes,z,weights(nn)),
             zero_normal=check(h.backward_with_normals_bytes,z,bytes(len(nn))),
             properties=check(h.plate_moments),rates=check(h.plate_moments_jacobian),
             step=check(h.export_step_bytes),edits=[])
    for dx in [-.0002,.0002]:
        u=t.copy()
        u[3]+=dx
        other=p.capture(u,n,retain_for_grad=keep)
        row['edits'].append(dict(shift=dx,layout=h.same_mesh_layout(other),
             replay=check(h.evaluate_frozen_f64_bytes,u),normal=check(h.evaluate_frozen_normals_f64_bytes,u),
             back=check(other.evaluate_frozen_f64_bytes,t),back_normal=check(other.evaluate_frozen_normals_f64_bytes,t)))
    row['reset']=[check(h.evaluate_frozen_f64_bytes,t),check(h.evaluate_frozen_normals_f64_bytes,t)]
    return row
for x in map(json.loads,gzip.open(a/'input.jsonl.gz')):
    if x['group']!='junction':continue
    for n in [48,128]:
        for keep in [True,False]:
            print(json.dumps(dict(id=x['id'],k=x['k'],n=n,keep=keep,**run(x,n,keep))),flush=True)
