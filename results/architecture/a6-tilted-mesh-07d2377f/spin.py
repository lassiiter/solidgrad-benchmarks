"""Exact point transport for tool angle. Check solver JVP and frozen evaluator separately."""
from probes import *
def inspect(tags,case,n,placed):
    t=case['theta']
    h=sg.Program.from_json(json.dumps(case['spec'])).capture(t,n)
    pts=coords(h.vertices_f64_bytes())
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    owners=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32)
    stock=np.zeros(len(pts),dtype=bool)
    if tags['form']=='cut':
        stock[np.unique(tri[(owners>=2)&(owners<=5)])]=True
        assert stock.sum()==8
    angle=math.radians(t[14])
    c,s=math.cos(angle),math.sin(angle)
    axis=np.array([0,-s,c])
    center=np.array([10+t[3]+t[10]+1.25*t[12],c*(7.5+t[11]),s*(7.5+t[11])])
    if placed:center+=np.array(tags['offset'])+[t[2],t[13],t[0]]
    v=np.cross(axis,pts-center)*math.radians(1.)
    v[stock]=0
    v[:,0]+=float(placed)
    def summary(u):
        gap=np.linalg.norm(v-u,axis=1)
        k=int(gap.argmax())
        return dict(peak=float(gap[k]),node=k,faces=sorted(set(owners[(tri==k).any(axis=1)].tolist())),expected=v[k].tolist(),observed=u[k].tolist(),bad=int(sum(gap>1e-6)))
    def fd(step):
        x,y=t.copy(),t.copy()
        x[2]+=step
        y[2]-=step
        return summary((coords(h.evaluate_frozen_f64_bytes(x))-coords(h.evaluate_frozen_f64_bytes(y)))/(2*step))
    return dict(jvp=summary(coords(h.forward_velocities_bytes(2))),fd=[trial(fd,h) for h in (1e-4,1e-2,.1)])
for tags,a,b in cases():
    for n in (48,128):
        print(json.dumps(dict(**tags,n=n,local=trial(inspect,tags,a,n,False),placed=trial(inspect,tags,b,n,True))),flush=True)
