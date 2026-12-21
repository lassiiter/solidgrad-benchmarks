"""For each single-use cap edge find its reversed wall use geometrically, without welding."""
from probes import *
def trace(x,n):
    h=sg.Program.from_json(json.dumps(x['spec'])).capture(x['theta'],n)
    pts=coords(h.vertices_f64_bytes())
    faces=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32).tolist()
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    owner={(u,v):f for f,(a,b,c) in zip(faces,tri.tolist(),strict=True) for u,v in [(a,b),(b,c),(c,a)]}
    assert len(owner)==3*len(tri)
    open_edges=[e for e in owner if e[::-1] not in owner]
    caps=[e for e in open_edges if owner[e] in [0,1]]
    walls=[e for e in open_edges if owner[e] in [6,8]]
    assert len(caps)==len(walls)==len(open_edges)//2
    pairs=[]
    for e in caps:
        gap=np.linalg.norm(pts[np.array(walls)[:,::-1]]-pts[list(e)],axis=2)
        idx=int(gap.max(axis=1).argmin())
        assert gap[idx].max()<1e-6
        w=walls.pop(idx)
        pairs.append(dict(cap=e,wall=w,faces=[owner[e],owner[w]],gap=gap[idx].tolist(),xyz=pts[list(e)+list(w)].tolist()))
    return dict(pairs=pairs,triangles=Counter(faces))
for tags,a,b in poses():
    if tags['form']=='cut' and tags['i'] in (0,6):
        for n in [48,128]:
            print(json.dumps(dict(**tags,n=n,**trace(b,n))))
