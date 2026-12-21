"""Separate cutter spin from final X and test independent signed oblique axes."""
from probes import *
from scipy.spatial.transform import Rotation
def split(tags,b,n,turn):
    t=b['theta']
    spec=deepcopy(b['spec'])
    c,s=math.cos(math.radians(t[14])),math.sin(math.radians(t[14]))
    axis=np.array([0.,-s,c])
    center=np.array([10+t[3]+t[10]+1.25*t[12],c*(7.5+t[11]),s*(7.5+t[11])])
    if turn:
        direction,angle=turn
        rotation=Rotation.from_rotvec(np.radians(angle)*np.array(direction)/np.linalg.norm(direction))
        axis=rotation.apply(axis)
        center=rotation.apply(center)
        nodes=spec['nodes']
        nodes.insert(10,dict(op='rotate_axis',target=9,axis=list(map(const,direction)),origin=[const(0.)]*3,angle_deg=const(angle)))
        nodes[11]['target']=10
        nodes[12]['target']=11
        spec['output']=12
    original=sg.Program.from_json(json.dumps(spec)).capture(t,n)
    center+=np.array(tags['offset'])+[t[2],t[13],t[0]]
    spec['num_params']=16
    spec['nodes'][-1]['x']['index']=15
    h=sg.Program.from_json(json.dumps(spec)).capture(t+[t[2]],n)
    h.check_mesh_motion()
    pts=coords(h.vertices_f64_bytes())
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    owners=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32)
    at=np.frombuffer(h.attr_triangles_u32_bytes(),np.uint32).reshape(-1,3)
    normals=coords(h.corner_normals_f64_bytes())
    assert h.vertices_f64_bytes()==original.vertices_f64_bytes() and h.triangles_u32_bytes()==original.triangles_u32_bytes()
    v=np.cross(axis,pts-center)*math.radians(1.)
    dn=np.cross(axis,normals)*math.radians(1.)
    if tags['form']=='cut':
        stock=(owners>=2)&(owners<=5)
        v[np.unique(tri[stock])]=0.
        dn[np.unique(at[stock])]=0.
    spin=coords(h.forward_velocities_bytes(2))
    shift=coords(h.forward_velocities_bytes(15))
    mixed=coords(original.forward_velocities_bytes(2))
    rng=np.random.default_rng(158)
    f=rng.normal(size=pts.shape)/len(pts)
    g=rng.normal(size=normals.shape)/len(normals)
    def pull(m):return m.backward_with_normals_bytes(f.tobytes(),g.tobytes())[0]
    y=pull(h)
    z=pull(original)
    peak=lambda x:float(np.linalg.norm(x,axis=1).max())
    edges=Counter((a,b) for u,v1,w in tri.tolist() for a,b in [(u,v1),(v1,w),(w,u)])
    return dict(spin=peak(spin-v),shift=peak(shift-[1,0,0]),sum=peak(mixed-spin-shift),mixed=peak(mixed-v-[1,0,0]),
        angular=abs(y[2]-float((v*f).sum()+(dn*g).sum())),translation=abs(y[15]-float(f[:,0].sum())),reverse=abs(z[2]-y[2]-y[15]),
        open=sum(c!=1 or edges[b,a]!=1 for (a,b),c in edges.items()))
rng=random.Random(158)
for tags,a,b in cases():
    for n in [48,128]:
        print(json.dumps(dict(**tags,n=n,turn=None,**trial(split,tags,b,n,None))),flush=True)
    if tags['group']=='original':
        turn=([rng.uniform(-1.,1.) for k in range(3)],rng.uniform(-175.,175.))
        print(json.dumps(dict(**tags,n=96,turn=turn,**trial(split,tags,b,96,turn))),flush=True)
