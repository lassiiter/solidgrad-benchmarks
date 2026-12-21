"""Paired f64 geometry, transport, native export and independent STEP import."""
from shift import *
from collections import Counter
def cases():
    rng=random.Random(157)
    for tags,a,b in poses():
        yield dict(**tags,group='original'),a,b
        q=deepcopy(a)
        t=q['theta']
        t[4:7]=[rng.uniform(18.,23.),rng.uniform(13.,16.),rng.uniform(9.6,10.4)]
        t[14]=rng.uniform(-88.,88.)
        w=deepcopy(b)
        w['theta']=t
        off=[0.,0.,0.]
        off[(tags['i']+1)%3]=(-1)**tags['i']*10**rng.uniform(5,8)
        w['spec']['nodes'][10].update(**dict(zip('xyz',map(const,off))))
        yield dict(tags,offset=off,group='additional'),q,w
def motion(h,t):
    out=dict(check=trial(h.check_mesh_motion))
    if out['check'] is not None:return out
    rng=np.random.default_rng(157)
    weights=rng.normal(size=(2,h.num_vertices,3))[0]/h.num_vertices
    normals=rng.normal(size=(h.num_corners,3))/h.num_corners
    a=trial(h.backward_with_normals_bytes,weights.tobytes(),normals.tobytes())
    if isinstance(a,dict):return dict(out,**a)
    def val(theta):
        return coords(h.evaluate_frozen_f64_bytes(theta)),coords(h.evaluate_frozen_normals_f64_bytes(theta))
    out['base']=float(np.max(np.abs(val(t)[0]-coords(h.vertices_f64_bytes()))))
    def compare(k):
        j=coords(h.forward_velocities_bytes(k))
        step=1e-4
        x,y=t.copy(),t.copy()
        x[k]+=step
        y[k]-=step
        p,n=val(x)
        q,m=val(y)
        v=(p-q)/(2*step)
        nd=(n-m)/(2*step)
        return dict(position=float(abs(j-v).max()),weighted=error(a[0][k],(weights*v).sum()+(normals*nd).sum()),speed=float(abs(j).max()))
    out['edits']={k:trial(compare,k) for k in [0,2,13,14]}
    return out
def inertia(h):
    j=np.array(h.plate_inertia_jacobian())
    rev=np.array([h.plate_inertia_pullback(w.tolist()) for w in loads]).T
    return dict(tensor=h.plate_inertia(),jac=j.tolist(),reverse=rev.tolist(),transpose=error(rev,j@loads.T))
def step_check(p,h,t,off,volume):
    raw=p.export_step_bytes(t)
    assert raw==h.export_step_bytes()
    a=shape(raw.decode())
    g=GProp_GProps()
    BRepGProp.VolumeProperties_s(a.translate(tuple(-off)).wrapped,g,1e-14)
    return dict(sha=hashlib.sha256(raw).hexdigest(),valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()),faces=len(a.Faces()),volume=error(g.Mass(),volume))
def mesh(part,kind,off,n):
    t=part['theta']
    p=sg.Program.from_json(json.dumps(part['spec']))
    h=p.capture(t,n)
    pts=coords(h.vertices_f64_bytes())
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    faces=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32)
    use=Counter()
    owners={}
    for fi,(a,b,c) in zip(faces.tolist(),tri.tolist(),strict=True):
        for u,v in [(a,b),(b,c),(c,a)]:
            use[u,v]+=1
            owners[u,v]=fi
    bad=[(u,v) for u,v in use if use[u,v]!=1 or use[v,u]!=1]
    same=Counter(tuple(sorted((f,owners[v,u]))) for (u,v),f in owners.items() if u<v and (v,u) in owners and f!=owners[v,u])
    other=Counter(owners[e] for e in bad)
    r,l,a,shift,sx,sy,hgt,ox,oy,oz,tx,ty,common,final,pose=t
    x,y,z=(pts-off).T
    c,s=math.cos(math.radians(pose)),math.sin(math.radians(pose))
    x,y,z=x-1.25*common,c*y+s*z,c*z-s*y
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    dx,dy=x-(10+shift+tx),y-(7.5+ty)
    u,v=c*dx+s*dy,c*dy-s*dx
    arc=np.hypot(np.maximum(abs(u)-l/2,0.),v)-r
    section=2*r*l+math.pi*r*r
    if kind=='cut':
        surface=np.maximum.reduce([ox-x,x-ox-sx,oy-y,y-oy-sy,oz-z,z-oz-hgt,-arc])
        volume=(sx*sy-section)*hgt
    else:
        surface=np.maximum.reduce([arc,-1-z,z-11])
        volume=section*12
    a,b,c=((pts-pts[0])[tri]).transpose(1,0,2)
    cross=np.cross(b-a,c-a)
    signed=float((a*cross).sum()/6)
    result=dict(vertices=len(pts),triangles=len(tri),signature=h.signature.as_tuple(),layout=hashlib.sha256(h.triangles_u32_bytes()+h.triangle_faces_u32_bytes()+h.attr_triangles_u32_bytes()).hexdigest(),
        bad=len(bad),unmatched=dict(other),shared={str(k):v for k,v in same.items()},euler=len(pts)-len({tuple(sorted(e)) for e in use})+len(tri),
        area=float(np.linalg.norm(cross,axis=1).min()/2),duplicates=len(tri)-len(set(map(tuple,np.sort(tri,axis=1)))),
        residual=float(abs(surface).max()),signed=signed,analytic=volume,volume=error(signed,volume),inertia=trial(inertia,h),
        motion=trial(motion,h,t))
    if n==48:result['step']=trial(step_check,p,h,t,off,volume)
    return result
if __name__=='__main__':
    for tags,a,b in cases():
        t=b['theta']
        off=np.array(tags['offset'])+[t[2],t[13],t[0]]
        for n in [48,128]:
            print(json.dumps(dict(**tags,n=n,theta=t,local=trial(mesh,a,tags['form'],np.zeros(3),n),placed=trial(mesh,b,tags['form'],off,n)),allow_nan=False),flush=True)
