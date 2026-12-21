"""Diagnostic sweep around, but outside, the roundoff event."""
from pathlib import Path
import sys, json, gzip
from solidgrad import _solidgrad as sg
b=Path('../solidgrad-benchmarks/results/architecture')
a=b/'a6-mixed-afae0450'
def result(f):
    try:f();return 'ok'
    except Exception as e:return type(e).__name__+': '+str(e)[:105]
def run(x,delta):
    t=x['theta'].copy()
    t[3]+=delta
    p=sg.Program.from_json(json.dumps(x['spec']))
    try:h=p.capture(t,48)
    except Exception as e:return dict(failed=type(e).__name__+': '+str(e)[:105])
    return dict(vertices=h.num_vertices,preflight=result(h.check_mesh_motion),
        rate=result(h.plate_moments_jacobian),motion=result(lambda:h.forward_velocities_bytes(3)),
        zero=result(lambda:h.backward_bytes(bytes(h.num_vertices*24))))
for x in map(json.loads,gzip.open(a/'input.jsonl.gz')):
    if x['group']=='junction':
        for step in (1e-4,1e-5,2e-6,5e-7,1e-8,1e-10):
            for delta in [-step,step]:
                print(json.dumps(dict(id=x['id'],k=x['k'],delta=delta,**run(x,delta))),flush=True)
