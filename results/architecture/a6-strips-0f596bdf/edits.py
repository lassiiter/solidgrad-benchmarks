"""Independent recapture and correspondence on each regular side, including unchanged indices."""
from pathlib import Path
import json,sys
import numpy as np
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,trial,coords
d=Path(__file__).parent
def run(x,n):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=np.array(x['theta'])
    h=p.capture(t.tolist(),n)
    delta=x['delta']
    def replay(u):
        c=p.capture(u.tolist(),n)
        same=h.same_mesh_layout(c)
        def evaluate(f,g):
            y=coords(f(u.tolist()))
            return error(y,coords(g())) if same else 'different'
        return dict(layout=same,positions=trial(evaluate,h.evaluate_frozen_f64_bytes,c.vertices_f64_bytes),
                    normals=trial(evaluate,h.evaluate_frozen_normals_f64_bytes,c.corner_normals_f64_bytes))
    edits=[]
    # Perturb toward and away from the event but never through it.
    # The scaled direction in degrees rotates the end less than a length edit.
    for k in range(4):
        dt=min(abs(delta)*.2,1e-6)*(10 if k==2 else 1)
        dv=np.eye(4)[k]*dt
        def central():
            q=[p.capture(u.tolist(),n) for u in (t+dv,t-dv)]
            if not all(h.same_mesh_layout(c) for c in q):return 'different'
            a,b=[coords(c.vertices_f64_bytes()) for c in q]
            v=coords(h.forward_velocities_bytes(k))
            return error((a-b)/(2*dt),v)
        edits.append(dict(dt=dt,plus=trial(replay,t+dv),minus=trial(replay,t-dv),fd=trial(central)))
    # Move farther on the same side for a well-resolved one-sided difference.
    shift=np.array([0,0,0,1.])*np.sign(delta)
    def one_sided():
        u=t+1e-6*shift
        c=p.capture(u.tolist(),n)
        if not h.same_mesh_layout(c):return 'different'
        a,b=coords(c.vertices_f64_bytes()),coords(h.vertices_f64_bytes())
        return error((a-b)*np.sign(delta)*1e6,coords(h.forward_velocities_bytes(3)))
    return dict(edits=edits,outward=trial(replay,t+1e-6*shift),one_sided=trial(one_sided),opposite=trial(replay,t-(abs(delta)+2e-6)*shift))
for x in map(json.loads,open(d/'input.jsonl')):
    if len(sys.argv)>1 and not x['id'].startswith(sys.argv[1]):continue
    if x['delta'] in (-1e-8,-1e-10):continue
    for n in (48,128):
        print(json.dumps(dict(id=x['id'],n=n,**trial(run,x,n))),flush=True)
