"""Material point and split-normal velocities from the design coordinates, in degrees and mm."""
from probes import *
def independent(tags,x,n,placed):
    t=x['theta']
    p=sg.Program.from_json(json.dumps(x['spec']))
    h=p.capture(t,n)
    h.check_mesh_motion()
    pts=coords(h.vertices_f64_bytes())
    normals=coords(h.corner_normals_f64_bytes())
    owner=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32)
    def tool(count,idx):
        use=np.ones(count,dtype=bool)
        if tags['form']=='cut':
            tri=np.frombuffer(idx,np.uint32).reshape(-1,3)
            use[np.unique(tri[(owner>=2)&(owner<=5)])]=False
        return use
    mask=tool(len(pts),h.triangles_u32_bytes())
    cn=tool(len(normals),h.attr_triangles_u32_bytes())
    c,s=math.cos(math.radians(t[14])),math.sin(math.radians(t[14]))
    axis=np.array([0.,-s,c])
    along=np.array([0.,c,s])
    ex=np.array([1.,0.,0.])
    offset=(np.array(tags['offset'])+[t[2],t[13],t[0]]) if placed else np.zeros(3)
    q=pts-offset
    ctr=(10+t[3]+t[10]+1.25*t[12])*ex+(7.5+t[11])*along
    dx=q-ctr
    r=math.radians(1.)
    # The moving opening is a swept line dilated by radius.
    length=math.radians(t[2])
    u=math.cos(length)*ex+math.sin(length)*along
    radial=dx-np.outer(dx@axis,axis)-np.outer(np.clip(dx@u,-t[1]/2,t[1]/2),u)
    radial[~mask]=0.
    vel={2:np.cross(axis,dx)*r*mask[:,None],0:radial/t[0],14:np.cross(ex,q)*r,13:np.zeros_like(pts)}
    if placed:
        vel[0][:,2]+=1.
        vel[2][:,0]+=1.
        vel[13][:,1]+=1.
    dn={2:np.cross(axis,normals)*r*cn[:,None],0:np.zeros_like(normals),14:np.cross(ex,normals)*r,13:np.zeros_like(normals)}
    rng=np.random.default_rng(158)
    f=rng.normal(size=pts.shape)/len(pts)
    g=rng.normal(size=normals.shape)/len(normals)
    fw=h.backward_bytes(f.tobytes())[0]
    ng=h.backward_with_normals_bytes(np.zeros_like(f).tobytes(),g.tobytes())[0]
    mixed=h.backward_with_normals_bytes(f.tobytes(),g.tobytes())[0]
    def check(k):
        w=coords(h.forward_velocities_bytes(k))
        a=float((f*vel[k]).sum());b=float((g*dn[k]).sum())
        j=np.linalg.norm(w-vel[k],axis=1)
        vs=dict(jvp=float(j.max()),bad=int((j>1e-6).sum()),vertex=abs(fw[k]-a),normal=abs(ng[k]-b),combined=abs(mixed[k]-a-b),transpose=abs(fw[k]-float((w*f).sum())))
        step=1e-4
        tx,ty=t.copy(),t.copy()
        tx[k]+=step
        ty[k]-=step
        nn=(coords(h.evaluate_frozen_normals_f64_bytes(tx))-coords(h.evaluate_frozen_normals_f64_bytes(ty)))/(2*step)
        vs['normal_fd']=float(np.linalg.norm(nn-dn[k],axis=1).max())
        if k==2:
            def fresh():
                x,y=p.capture(tx,n),p.capture(ty,n)
                if not (h.same_mesh_layout(x) and h.same_mesh_layout(y)):return 'different'
                def delta(f):return (coords(f(x))-coords(f(y)))/(2*step)
                return dict(position=float(np.linalg.norm(delta(lambda z:z.vertices_f64_bytes())-vel[k],axis=1).max()),normal=float(np.linalg.norm(delta(lambda z:z.corner_normals_f64_bytes())-dn[k],axis=1).max()))
            vs['fresh']=trial(fresh)
        return vs
    return dict(axes={k:trial(check,k) for k in vel},seed=h.analytical_seeding_stats())
if __name__=='__main__':
    for tags,a,b in cases():
        for n in (48,128):
            print(json.dumps(dict(**tags,n=n,local=trial(independent,tags,a,n,False),placed=trial(independent,tags,b,n,True)),allow_nan=False),flush=True)
