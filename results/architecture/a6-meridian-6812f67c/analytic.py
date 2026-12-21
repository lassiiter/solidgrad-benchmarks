"""Left semicircle only. Index stations by their expected sketch samples, including vertical layers."""
from compare import *
import random
from design import const
from rates import coords,sg,np,trial,hashlib,sys
def sequence():
    if 'pose' in sys.argv:
        rng=random.Random(154)
        for i in range(48):
            s=rng.uniform(.0008,.002)
            delta=rng.uniform(4.5e-7,2e-6)*rng.choice([-1,1])
            y=make('p'+str(i),s,0.,rng.choice([-1,1]),i%4!=0,'tool',delta,'after')
            angles=[rng.uniform(-70.,70.) for _ in range(3)]
            offset=[rng.uniform(-12e4,12e4) if i%4==3 or k==i%3 else 0. for k in range(3)]
            spec=y['spec']
            ns=spec['nodes']
            tr=ns.pop()
            ns.append(dict(op='rotate',x_deg=const(angles[0]),y_deg=const(angles[1]),z_deg=const(angles[2]),target=tr['target']))
            tr.update(target=tr['target']+1,x=const(offset[0]),y=const(offset[1]),z=const(offset[2]))
            ns.append(tr)
            spec['output']+=1
            yield dict(y,angles=angles,offset=offset)
        return
    yield from cases()
    for x in rows('extra-new'):
        t=make('r'+x['id'],x['scale'],x['x'],x['k'],x['split'],x['order'],x['delta'],x['place'])
        t['theta']=x['theta']
        yield t
def run(x,n):
    t=x['theta'];s=x['scale'];dx=x['x']
    p=sg.Program.from_json(json.dumps(x['spec']))
    h=p.capture(t,n)
    h.check_mesh_motion()
    v=coords(h.vertices_f64_bytes())
    angle=math.radians(t[2]);ca,sa=math.cos(angle),math.sin(angle)
    # The grid includes the exact two tangencies. Interior Z samples
    # exclude endpoints of each chart and split. Work in radius units.
    width=32 if n==48 and x['split'] else n//2
    points=[(i,z) for i in range(width+1) for z in (0,5,10) if z!=5 or (0<i<width and (not x['split'] or i!=width//2))]
    idx=np.array([i for i,z in points])
    a=math.pi*(.5+idx/width)
    u=np.cos(a);w=np.sin(a)
    uv=np.array([u-t[1]/(2*s),w]).T
    rot=np.array([[ca,sa],[-sa,ca]])
    r=uv@rot
    home=np.column_stack([r+[10.+t[3]/s,7.5],[z for i,z in points]])
    rx,ry,rz=np.radians(x.get('angles',[0.,0.,0.]))
    x1,y1,z1=np.cos([rx,ry,rz])
    x2,y2,z2=np.sin([rx,ry,rz])
    R=np.array([[1,0,0],[0,x1,-x2],[0,x2,x1]])@np.array([[y1,0,y2],[0,1,0],[-y2,0,y1]])@np.array([[z1,-z2,0],[z2,z1,0],[0,0,1]])
    offsets=(v-x.get('offset',[dx,0.,0.]))@R/s
    dist=np.linalg.norm(home[:,None]-offsets[None],axis=2)
    ids=dist.argmin(axis=1)
    gap=float(dist[np.arange(len(ids)),ids].max())
    assert len(set(ids))==len(points) and gap<1e-6 and (np.sum(dist<1e-6,axis=1)==1).all(),(gap,len(set(ids)),len(points))
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    attr=np.frombuffer(h.attr_triangles_u32_bytes(),np.uint32).reshape(-1,3)
    faces=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32)
    wall=np.isin(tri,ids).all(axis=1)&(np.ptp(offsets[tri,2],axis=1)>1.)
    assert len(set(faces[wall]))==1+int(x['split'])
    rows=np.flatnonzero(idx==width//2)
    # Differentiate the rigid mapping at fixed station and fixed shift.
    m=np.array([s,s,1.,s])
    j=np.zeros((4,len(ids),3))
    j[0,:,:2]=np.array([u,w]).T@rot
    j[1,:,:2]=[-.5*ca,-.5*sa]
    j[2,:,:2]=np.column_stack([-r[:,1],r[:,0]])*(math.pi/180.)
    j[3,:,0]=1.
    j=j@R.T
    buf=np.stack([coords(h.forward_velocities_bytes(k)) for k in range(4)])*m[:,None,None]/s
    vel=buf[:,ids]
    errors=np.abs(j-vel)
    load=np.zeros_like(v)
    load[ids]=np.sin(np.arange(len(ids)*3).reshape(-1,3)*.347+.1)/len(ids)
    load[ids[rows[0]],1]+=1.
    load[ids[rows[-1]],1]-=.25
    want=(j*load[ids]).sum(axis=(1,2))
    g=np.array(h.backward_bytes(load.tobytes())[0])*m/s
    dot=(buf*load).sum(axis=(1,2))
    nrm=coords(h.corner_normals_f64_bytes())
    corners=np.unique(attr[wall])
    # The cylindrical wall rotates rigidly too. Cap normals stay fixed.
    signed=np.zeros_like(nrm)
    signed[corners]=np.cos(np.arange(len(corners)*3).reshape(-1,3)*.131+.1)/len(corners)
    z=R[:,2]
    ng=np.sum(signed*np.cross(z,nrm))*math.pi/180.
    pull=h.backward_with_normals_bytes(bytes(v.nbytes),signed.tobytes())[0]
    sig=hashlib.sha256(b''.join(a.tobytes() for a in [v,tri,attr,faces,nrm,ids.astype(np.int64)])).hexdigest()
    rec=dict(count=len(ids),faces=sorted(map(int,set(faces[wall]))),signature=sig,gap=gap,steps=h.analytical_seeding_stats(),
        velocity=errors.max(axis=(1,2)).tolist(),center=errors[2,rows].max(),adjoint=abs(g-dot).max(),load=abs(want-g).max(),
        normal_angle=abs(pull[2]-ng),normal_other=abs((np.array(pull)*m)[[0,1,3]]).max(),
        center_ids=ids[rows].tolist(),index25=dict(jvp=buf[2,25].tolist(),expected=j[2,int(np.flatnonzero(ids==25)[0])].tolist()) if 25 in ids else None)
    return rec
for x in sequence():
    for n in (48,128):
        print(json.dumps(dict(id=x['id'],n=n,split=x['split'],**trial(run,x,n)),allow_nan=False),flush=True)
