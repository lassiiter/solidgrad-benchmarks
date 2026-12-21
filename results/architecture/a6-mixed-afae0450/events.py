"""Check topology on each side of the exact junction. Do not difference unrelated nodes."""
from pathlib import Path
import json,sys
import numpy as np
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import trial,error
d=Path(__file__).parent
def run(row,n):
    p=sg.Program.from_json(json.dumps(row['spec']))
    t=np.asarray(row['theta'])
    h=p.capture(t.tolist(),n)
    v=np.frombuffer(h.vertices_f64_bytes(),'d').reshape(-1,3)
    w=np.cos(np.arange(v.size)*.31).reshape(v.shape)/len(v)
    def jvp():
        vel=np.frombuffer(h.forward_velocities_bytes(3),'d').reshape(v.shape)
        ids=np.flatnonzero((abs(v[:,0]-20.)<1e-8)&(v[:,1]>.1)&(v[:,1]<14.9))
        return dict(vertices=len(v),delta_y=vel[ids,1].tolist(),signed=(vel*w).sum())
    def vjp(a):return h.backward_bytes(a)[0][3]
    def side(sign):
        u=t.copy()
        u[3]+=sign*2e-4
        fresh=p.capture(u.tolist(),n)
        return dict(layout=h.same_mesh_layout(fresh),vertices=len(fresh.vertices_f64_bytes())//24,
                    replay=trial(lambda:len(h.evaluate_frozen_f64_bytes(u.tolist()))),
                    normal=trial(lambda:len(h.evaluate_frozen_normals_f64_bytes(u.tolist()))),
                    back=trial(lambda:len(fresh.evaluate_frozen_f64_bytes(t.tolist()))))
    return dict(forward=trial(jvp),backward=trial(vjp,w.tobytes()),zero=trial(vjp,bytes(v.nbytes)),
                left=trial(side,-1),right=trial(side,1))
for row in map(json.loads,open(d/'input.jsonl')):
    if row['group']=='junction':
        for n in (48,128):
            print(json.dumps(dict(id=row['id'],n=n,**trial(run,row,n)),allow_nan=False))
