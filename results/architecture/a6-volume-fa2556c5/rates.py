"""Signed section and rates, any extra solids only. Keep the f64 inputs and world placement."""
from frames import *
import torch
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-mixed-afae0450')
from oracle import section
from measure import coords,trial,load
sys.path.insert(0,str(d))
from placements import inspect_world
def run(x,n,keep):
    s=x['scale'];dx=x['x']
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=np.array(x['theta'])
    h=p.capture(t.tolist(),n,2,None,keep)
    step=h.export_step_bytes()
    assert step==p.export_step_bytes(t.tolist())
    M=np.array([s,s,1.,s])
    powers=s**np.array([3,4,4,4]+[5]*6)
    u=torch.tensor(t/M,dtype=torch.float64)
    ref=section(u,64).numpy()
    jac=torch.autograd.functional.jacobian(lambda t:section(t,64),u).numpy()
    v=coords(h.vertices_f64_bytes())
    local=(v-[dx,0,0])/s
    ids=np.flatnonzero((abs(local[:,0]-20.)<1e-7)&(local[:,1]>.1)&(local[:,1]<14.9))
    owner=np.argmin(abs(local[ids,1,None]-ref[10:]),axis=1)
    assert sorted(owner)==[0,0,1,1],(owner,local[ids])
    def body():
        vals=np.array(h.plate_moments()+h.plate_inertia())/powers
        j=np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T/powers[:,None]*M
        a=ref[:10].copy()
        b=jac[:10].copy()
        a[1]+=a[0]*dx/s
        b[1]+=b[0]*dx/s
        g=trial(lambda:error(np.array(h.plate_inertia_pullback(load.tolist()))*M/s**5,load@b[4:]))
        return dict(values=error(vals,a),jac=error(j,b),vol=error(vals[0],a[0]),vol_jac=error(j[0],b[0]),signed=g,inertia=error(vals[4:],a[4:]),inertia_jac=error(j[4:],b[4:]))
    def motion():
        vel=np.stack([coords(h.forward_velocities_bytes(i)) for i in range(4)])*M[:,None,None]/s
        refv=np.zeros_like(vel[:,ids]);refv[:,:,1]=jac[10:][owner].T
        w=np.cos(np.arange(v.size).reshape(v.shape)*.31)/len(v)
        g,stats=h.backward_bytes(w.tobytes())
        normal=coords(h.corner_normals_f64_bytes())
        q=np.sin(np.arange(normal.size).reshape(normal.shape)*.24)/len(normal)
        gn=np.array(h.backward_with_normals_bytes(bytes(v.nbytes),q.tobytes())[0])*M
        out=dict(roots=error(local[ids,1],ref[10:][owner]),rate=error(vel[:,ids],refv),adjoint=error(np.array(g)*M/s,(vel*w).sum(axis=(1,2))),grad=gn.tolist(),edits=[])
        for dt in [1e-4,1e-5]:
            for k,direction in enumerate(np.eye(4)*M*dt):
                xs=[(t+sign*direction).tolist() for sign in (1,-1)]
                def compare():
                    caps=[p.capture(y,n) for y in xs]
                    def central(a,b):return (coords(a)-coords(b))/(2*dt)
                    ok=all(h.same_mesh_layout(c) for c in caps)
                    e=dict(same=ok)
                    if ok:
                        e['fresh']=error(central(*[c.vertices_f64_bytes() for c in caps])/s,vel[k])
                        e['normal']=error(gn[k],(central(*[c.corner_normals_f64_bytes() for c in caps])*q).sum())
                    return e
                def freeze():
                    a,b=[coords(h.evaluate_frozen_f64_bytes(y)) for y in xs]
                    m,z=[coords(h.evaluate_frozen_normals_f64_bytes(y)) for y in xs]
                    return dict(frozen=error((a-b)/(2*dt*s),vel[k]),normal=error(gn[k],((m-z)*q).sum()/(2*dt)))
                out['edits'].append(dict(k=k,dt=dt,fresh=trial(compare),frozen=trial(freeze)))
        return out
    def forward(dt):
        v1=np.stack([coords(h.forward_velocities_bytes(i,dt)) for i in range(4)])*M[:,None,None]/s
        return error(v1[:,ids,1],jac[10:][owner].T)
    return dict(probes=[trial(forward,hstep) for hstep in [1e-6,1e-7,1e-8]],sha=hashlib.sha256(step).hexdigest(),stats=trial(h.analytical_seeding_stats),body=trial(body),motion=trial(motion),preflight=trial(h.check_mesh_motion))
if __name__=='__main__':
    for x,a,b in zip(programs,rows('old-native'),rows('after-native'),strict=True):
        if 'body' in a or 'body' not in b:continue
        w=export(x)
        if 'emit' in sys.argv:
            print(json.dumps([x['id'],'world',w]))
            continue
        y=shape(w)
        for n in [48,128]:
            for keep in [True,False]:
                print(json.dumps(dict(id=x['id'],n=n,keep=keep,world=inspect_world(x,y),inv=check(x,y.translate((-x['x'],0.,0.))),**trial(run,x,n,keep)),allow_nan=False),flush=True)
