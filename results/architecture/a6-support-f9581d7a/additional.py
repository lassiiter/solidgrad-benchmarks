"""Check exact transverse changes on independent dimensions and signed rotations."""
import json, sys, math, random, torch, tempfile
import numpy as np
from pathlib import Path
from validation.adocct import bench
from solidgrad import _solidgrad as sg
from oracle import section
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a5-order-f266e8be')
from wall_order import place_sketch
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,trial,step,mesh,load
rng=random.Random(142811)
def verify(p,t,n,path):
    tt=torch.tensor(t,dtype=torch.float64)
    y=section(tt)
    j=torch.autograd.functional.jacobian(section,tt)[:10].numpy()
    ref=dict(values=y[:10].tolist(),mouth=y[10:].tolist())
    h=p.capture(t,n)
    values=error(h.plate_moments()+h.plate_inertia(),ref['values'])
    jac=error(np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T,j)
    signed=error(h.plate_inertia_pullback(load.tolist()),load@j[4:])
    sides=[]
    for dx in [-.0001,.0001]:
        u=t.copy()
        u[3]+=dx
        g=p.capture(u,n)
        g.check_mesh_motion()
        sides.append(dict(layout=g.same_mesh_layout(h),forward=trial(lambda:len(h.evaluate_frozen_f64_bytes(u))),
                        back=trial(lambda:len(g.evaluate_frozen_normals_f64_bytes(t)))))
    return dict(mesh=mesh(h),step=step(h.export_step_bytes(),path,ref),values=values,jac=jac,signed=signed,
                preflight=trial(h.check_mesh_motion),zero=trial(lambda:h.backward_bytes(bytes(h.num_vertices*24))[0]),sides=sides)
with tempfile.TemporaryDirectory() as tmp:
    for i in range(16):
        r,l,a=rng.uniform(.6,1.65),rng.uniform(4.,6.5),(-1)**i*rng.uniform(5.,48.)
        c,s=math.cos(math.radians(a)),abs(math.sin(math.radians(a)))
        for k in (-1,1):
            for split in [False,True]:
                x=10.-l*c/2-k*r*s
                t=[r,l,a,x]
                spec=dict(q=[r,l],angle=a,shift=x,cut=True,split=split)
                for order,model in [('tool',bench.slot_plan(spec,pose=True)),('sketch',place_sketch(spec))]:
                    p=sg.Program.from_json(model.spec_json)
                    n=48 if i%2==i//2%2 else 128
                    result=trial(verify,p,t,n,Path(tmp)/'exchange.step')
                    print(json.dumps(dict(i=i,split=split,k=k,order=order,theta=t,n=n,**result),allow_nan=False),flush=True)
