"""New dimensions and short trims on the two sides of each change in support."""
from pathlib import Path
import torch,random,math,json,sys,tempfile
import numpy as np
from validation.adocct import bench
from solidgrad import _solidgrad as native
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a5-order-f266e8be')
from wall_order import place_sketch
from oracle import section,measure,solid
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import mesh,trial,error,step
w=np.array([.3,-.7,.4,-.2,.8,-.5])
def verify(h,t,path):
    tt=torch.tensor(t,dtype=torch.float64)
    v=section(tt)
    j=torch.autograd.functional.jacobian(section,tt)
    ref=dict(values=v[:10].tolist(),mouth=v[10:].tolist())
    def rates():
        a=h.plate_moments()+h.plate_inertia()
        b=np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T
        c=h.plate_inertia_pullback(w.tolist())
        return dict(values=error(a,v[:10]),jac=error(b,j[:10]),reverse=error(c,w@j[4:10].numpy()))
    def velocity():
        p=np.frombuffer(h.vertices_f64_bytes(),'d').reshape(-1,3)
        indices=np.flatnonzero((abs(p[:,0]-20)<1e-8)&(p[:,1]>.1)&(p[:,1]<14.9))
        m=np.argmin(abs(p[indices,1,None]-ref['mouth']),axis=1)
        assert sorted(m)==[0,0,1,1]
        dv=np.stack([np.frombuffer(h.forward_velocities_bytes(i),'d').reshape(-1,3)[indices] for i in range(4)])
        expected=np.zeros_like(dv)
        expected[:,:,1]=j[10:].numpy()[m].T
        return error(dv,expected)
    return dict(mesh=trial(mesh,h),step=trial(lambda:step(h.export_step_bytes(),path,ref)),stats=trial(h.analytical_seeding_stats),
                rates=trial(rates),motion=trial(velocity))
def crossing(p,t,u,n,path):
    h=p.capture(t,n)
    q=p.capture(u,n)
    def replay(h,u):
        return [trial(lambda:len(f(u))) for f in [h.evaluate_frozen_f64_bytes,h.evaluate_frozen_normals_f64_bytes]]
    return dict(before=trial(verify,h,t,path),after=trial(verify,q,u,path),
        layout=h.same_mesh_layout(q),forward=replay(h,u),back=replay(q,t),
        reset=replay(h,t),again=replay(q,u))
rng=random.Random(141507)
with tempfile.TemporaryDirectory() as tmp:
    for i in range(12):
        r,l,a=rng.uniform(.85,1.45),rng.uniform(4.2,6.3),(-1)**i*rng.uniform(8.,40.)
        c,s=math.cos(math.radians(a)),abs(math.sin(math.radians(a)))
        for branch in (-1,1):
            gap=2e-4 if i<6 else 2e-2
            for split in [False,True]:
                x=10.-l*c/2-branch*r*s
                t=[r,l,a,x-gap]
                u=[r,l,a,x+gap]
                spec=dict(q=[r,l],angle=a,shift=t[3],cut=True,split=split)
                model=place_sketch(spec) if i%4 in [0,3] else bench.slot_plan(spec,pose=True)
                p=native.Program.from_json(model.spec_json)
                n=48 if i%3 else 128
                result=trial(crossing,p,t,u,n,Path(tmp)/'tmp.step')
                print(json.dumps(dict(i=i,split=split,branch=branch,theta=t,edit=u,n=n,**result),allow_nan=False),flush=True)
