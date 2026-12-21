"""Inspect the STEP and vertex correspondence for both sides of the clearance threshold."""
import json,sys,math,tempfile
from pathlib import Path
import numpy as np,torch
from solidgrad import _solidgrad as sg
from oracle import section
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import step,trial,error,mesh,coords
d=Path(__file__).parent
inputs={x['id']:x for x in map(json.loads,open(d/'input.jsonl'))}
def run(row,path):
    x=inputs[row['id']]
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta'].copy()
    t[3]+=row['delta']
    h=p.capture(t,48)
    tt=torch.tensor(t,dtype=torch.float64)
    y=section(tt)
    ref=dict(values=y[:10].tolist(),mouth=y[10:].tolist())
    def motion():
        pos=coords(h.vertices_f64_bytes())
        points=np.flatnonzero((abs(pos[:,0]-20)<1e-9)&(pos[:,1]>.1)&(pos[:,1]<14.9))
        roots=pos[points,1]
        vel=coords(h.forward_velocities_bytes(3))[points]
        nearest=np.array([min(abs(roots-v)) for v in ref['mouth']])
        speed=torch.autograd.functional.jacobian(section,tt)[10:,3].numpy()
        picks=np.argmin(abs(roots[:,None]-np.array(ref['mouth'])),axis=0)
        return dict(count=len(points),root=max(nearest),speed=error(vel[picks,1],speed))
    def neighbor(delta):
        u=t.copy()
        u[3]+=delta
        other=p.capture(u,48)
        return dict(layout=h.same_mesh_layout(other),
                    replay=trial(lambda:len(h.evaluate_frozen_f64_bytes(u))),
                    vertices=other.num_vertices)
    return dict(mesh=trial(mesh,h),stats=trial(h.analytical_seeding_stats),
                step=trial(lambda:step(h.export_step_bytes(),path,ref)),
                motion=trial(motion),left=trial(neighbor,-2e-6),right=trial(neighbor,2e-6))
with tempfile.TemporaryDirectory() as tmp:
    for row in map(json.loads,open(d/'band.jsonl')):
        if abs(row['delta'])>2e-6 or 'failed' in row:continue
        print(json.dumps(dict(id=row['id'],delta=row['delta'],**trial(run,row,Path(tmp)/'sample.step')),allow_nan=False),flush=True)
