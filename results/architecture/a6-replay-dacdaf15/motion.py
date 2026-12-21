"""Compare the original frozen plan, fresh local plan and rebuilt edits."""
import json,sys,tempfile
from pathlib import Path
import numpy as np
import torch
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,coords,mesh,step,trial
from control import values,mouth

def verify(row,path):
    p=sg.Program.from_json(json.dumps(row['spec']))
    n=row['n']
    base=p.capture(row['theta'],n)
    t=np.array(row['edit'])
    fresh=p.capture(t.tolist(),n)
    same=base.same_mesh_layout(fresh)
    anchor=torch.tensor(t,dtype=torch.float64)
    ref=dict(mouth=mouth(anchor).tolist(),values=values(anchor).tolist())
    v=coords(fresh.vertices_f64_bytes())
    nv=coords(fresh.corner_normals_f64_bytes())
    w=np.cos(np.arange(v.size)*.31).reshape(v.shape)/len(v)
    q=np.sin(np.arange(nv.size)*.24).reshape(nv.shape)/len(nv)
    zp,zn=bytes(v.nbytes),bytes(nv.nbytes)
    def load(a,b):
        return np.array(fresh.backward_with_normals_bytes(a,b)[0])
    pos=load(w.tobytes(),zn)
    normal=load(zp,q.tobytes())
    both=load(w.tobytes(),q.tobytes())
    z=load(zp,zn)
    # Choose opposite position and normal loads that cancel in the
    # shift column. Other parameters remain independently observable.
    scale=-pos[3]/normal[3]
    cancel=load(w.tobytes(),(scale*q).tobytes())
    jac=np.stack([coords(fresh.forward_velocities_bytes(i)) for i in range(4)])
    ids=np.flatnonzero((abs(v[:,0]-20.)<1e-8)&(v[:,1]>.1)&(v[:,1]<14.9))
    owner=np.argmin(abs(v[ids,1,None]-np.array(ref['mouth'])),axis=1)
    assert sorted(owner)==[0,0,1,1]
    motion=torch.autograd.functional.jacobian(mouth,anchor).numpy()
    target=np.zeros((4,len(ids),3))
    target[:,:,1]=motion[owner].T
    r=dict(stats=fresh.analytical_seeding_stats(),layout=same,mesh=mesh(fresh),
           step=trial(lambda:step(fresh.export_step_bytes(),path,ref)),
           roots=error(jac[:,ids],target),adjoint=error(pos,(jac*w).sum(axis=(1,2))),
           add=error(both,pos+normal),cancel=error(cancel,pos+scale*normal),
           zero=error(z,np.zeros(4)),shift_zero=abs(cancel[3]),scale=scale,probes=[])
    # Editing through an invalid topological branch must not poison
    # either endpoint. Check both direction and recovery at the center.
    def replay(h,t,ref):
        return dict(positions=error(coords(h.evaluate_frozen_f64_bytes(t)),coords(ref.vertices_f64_bytes())),
                    normals=error(coords(h.evaluate_frozen_normals_f64_bytes(t)),coords(ref.corner_normals_f64_bytes())))
    r['back']=trial(replay,fresh,row['theta'],base)
    r['reset']=replay(fresh,t.tolist(),fresh)
    r['again']=replay(base,row['theta'],base)
    h=1e-7
    for k,delta in enumerate(h*np.eye(4)):
        edits=[(t+side*delta).tolist() for side in (1,-1)]
        new=[p.capture(u,n) for u in edits]
        layout=all(fresh.same_mesh_layout(c) for c in new)
        def slope(pair):return (coords(pair[0])-coords(pair[1]))/(2*h)
        def compare(dv,dn):
            return dict(position=error(dv,jac[k]),normal=error((q*dn).sum(),normal[k]),
                        combined=error((w*dv).sum()+(q*dn).sum(),both[k]))
        def frozen(plan):
            return compare(slope([plan.evaluate_frozen_f64_bytes(u) for u in edits]),
                           slope([plan.evaluate_frozen_normals_f64_bytes(u) for u in edits]))
        probe=dict(k=k,layout=layout,local=trial(frozen,fresh))
        if same:probe['wide']=trial(frozen,base)
        if layout:
            probe['fresh']=compare(slope([c.vertices_f64_bytes() for c in new]),
                                   slope([c.corner_normals_f64_bytes() for c in new]))
        r['probes'].append(probe)
    return r

with tempfile.TemporaryDirectory() as folder:
    for row in map(json.loads,open(Path(__file__).parent/'edits.jsonl')):
        result=trial(verify,row,Path(folder)/'plate.step')
        print(json.dumps({k:row[k] for k in ('id','n','gap')}|result,allow_nan=False),flush=True)
