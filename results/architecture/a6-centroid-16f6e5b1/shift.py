"""Chained output shifts after a tilted slot or prism, including shared inputs."""
from study import *
def poses():
    rng=random.Random(156)
    for label,x,ref in variants():
        i=label['id']
        for form in ['cut','prism']:
            part=deepcopy(x)
            spec=part['spec']
            ns=spec['nodes']
            # Reuse the final X rotation, with either the cutter or the cut as input.
            if form=='prism':ns[9]['target']=ns[8]['b']
            spec['output']=9
            base=deepcopy(part)
            along=i%3
            offset=[rng.choice([-1,1])*rng.uniform(1e7,1e8) if (j==along or i%4==0) else 0. for j in range(3)]
            ns.insert(10,dict(op='translate',target=9,**dict(zip('xyz',map(const,offset)))))
            ns[11].update(target=10,x=dict(op='param',index=2),z=dict(op='param',index=0))
            spec['output']=11
            yield dict(i=i,form=form,offset=offset),base,part
def capture(data,keep):
    p=sg.Program.from_json(json.dumps(data['spec']))
    return p.capture(data['theta'],48,2,None,keep)
def evaluate(data,h):
    y=h.plate_inertia()
    j=h.plate_inertia_jacobian()
    r=[h.plate_inertia_pullback(w.tolist()) for w in loads]
    v=capture(data,False)
    assert h.vertices_f64_bytes()==v.vertices_f64_bytes()
    assert h.triangles_u32_bytes()==v.triangles_u32_bytes()
    return dict(tensor=y,jac=j,reverse=r,inference=v.plate_inertia())
def run(a,b):
    local=capture(a,True)
    h=capture(b,True)
    sig=hashlib.sha256(h.vertices_f64_bytes()+h.triangles_u32_bytes()+h.corner_normals_f64_bytes()).hexdigest()
    u=trial(evaluate,a,local)
    v=trial(evaluate,b,h)
    mesh_indices=lambda m:(m.triangles_u32_bytes(),m.attr_triangles_u32_bytes(),m.triangle_faces_u32_bytes())
    verts=coords(h.vertices_f64_bytes())
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    from collections import Counter
    counts=Counter(map(tuple,edges))
    paired=all(n==1 and counts[y,x]==1 for (x,y),n in counts.items())
    sides=np.cross(verts[tri[:,1]]-verts[tri[:,0]],verts[tri[:,2]]-verts[tri[:,0]])
    area=float(np.linalg.norm(sides,axis=1).min()/2)
    target=coords(local.vertices_f64_bytes())
    t=b['theta']
    shift=np.array(list(map(lambda k:b['spec']['nodes'][10][k]['value'],'xyz')))+[t[2],t[13],t[0]]
    # The programs differ, so compare triangle arrays and geometry directly.
    local_pts=verts-shift
    def nearest(a,b):return float(np.linalg.norm(a[:,None]-b[None,:],axis=2).min(axis=1).max())
    gap=max(nearest(local_pts,target),nearest(target,local_pts))
    row=dict(mesh=sig,layout=mesh_indices(local)==mesh_indices(h),paired=paired,min_area=area,gap=gap,local=u,placed=v)
    if 'failure' not in v and 'failure' not in u:
        row['errors']={k:error(v[k],u[k]) for k in u}
        row['exact']=u==v and v['inference']==v['tensor']
    return row
if __name__=="__main__":
    for tags,a,b in poses():
        print(json.dumps(dict(**tags,**trial(run,a,b)),allow_nan=False),flush=True)
