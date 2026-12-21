"""Randomized extension of the world-tool cases, fixed seed 153."""
from design import make
from frames import *
import random,torch
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-mixed-afae0450')
from oracle import section
from measure import trial,mesh
def rows_random():
    rng=random.Random(153)
    for i in range(48):
        s=rng.uniform(.0008,.002)
        x=rng.uniform(8e4,12e4)*(-1 if i%2 else 1)
        delta=rng.uniform(4.5e-7,2.e-6)*(-1 if i%4<2 else 1)
        k=-1 if i%8<4 else 1
        z=make(str(i),s,x,k,bool((i//8)%2),'tool',delta,'before')
        angle=rng.uniform(9.,36.)
        a=math.radians(angle)
        z['theta'][2:]=[angle,s*(10-k*math.sin(a)-3*math.cos(a))+delta]
        yield z
def run(x):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta'];s=x['scale']
    h=p.capture(t,48)
    val=section(torch.tensor([t[0]/s,t[1]/s,t[2],t[3]/s],dtype=torch.float64),64)
    refs[tuple(t)]={'values':val[:10].tolist()}
    def step():
        w=h.export_step_bytes()
        y=shape(w.decode())
        a=check(x,y.translate((-x['x'],0.,0.)))
        return dict(same=w==p.export_step_bytes(t),shells=len(y.Shells()),**a)
    return dict(mesh=trial(mesh,h),preflight=trial(h.check_mesh_motion),step=trial(step),stats=trial(h.analytical_seeding_stats))
for x in rows_random():
    print(json.dumps({**{k:v for k,v in x.items() if k!='spec'},**trial(run,x)},allow_nan=False),flush=True)
