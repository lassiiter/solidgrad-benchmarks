"""Count changes of row count separately from changes at fixed mesh sizes."""
from probes import *
def study(tags,b,n):
    p=sg.Program.from_json(json.dumps(b['spec']))
    t=b['theta']
    def capture(delta):
        q=t.copy()
        q[2]+=delta
        return p.capture(q,n)
    h=capture(0)
    move=coords(h.forward_velocities_bytes(12))
    def compare(g):
        ta,tb=[np.frombuffer(x.triangles_u32_bytes(),np.uint32).reshape(-1,3) for x in [h,g]]
        fa,fb=[np.frombuffer(x.triangle_faces_u32_bytes(),np.uint32) for x in [h,g]]
        byface=lambda f:[int((f==i).sum()) for i in range(max(f.tolist())+1)]
        s=byface(fa)
        m=byface(fb)
        assert len(s)==len(m)
        faces=[i for i in range(len(s)) if not np.array_equal(ta[fa==i],tb[fb==i])]
        return dict(layout=h.same_mesh_layout(g),signature=h.signature.as_tuple()==g.signature.as_tuple(),base=s,edited=m,faces=faces,vertices=[h.num_vertices,g.num_vertices])
    return dict(common=float(abs(move-[1.25,0,0]).max()),edits=[trial(lambda:compare(capture(x))) for x in [1e-4,-1e-4]])
for tags,a,b in cases():
    for n in [48,128]:
        print(json.dumps(dict(**tags,n=n,**trial(study,tags,b,n)),allow_nan=False),flush=True)
