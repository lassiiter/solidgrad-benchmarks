"""Independent rotated section quadrature, fresh edits and signed pullbacks."""
from rates import *
from design import make,const,deepcopy
from functools import lru_cache
import random
loads=np.vstack((np.eye(6),load))
@lru_cache(None)
def reference(t):
    u=torch.tensor(t,dtype=torch.float64)
    return torch.autograd.functional.jacobian(lambda q:section(q,64)[4:10],u).numpy().T
def measure_rows(x,ref,edit):
    s=x['scale']
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=np.array(x['theta'])
    M=np.array([s,s,1.,s]) if len(t)==4 else np.ones_like(t)
    h=p.capture(t.tolist(),48)
    j=np.array(h.plate_inertia_jacobian())*M[:,None]/s**5
    y=np.array([h.plate_inertia_pullback(w.tolist()) for w in loads]).T*M[:,None]/s**5
    v=j@loads.T
    z=ref@loads.T
    def one(k,step):
        dt=M[k]*step
        ts=[t.copy(),t.copy()]
        ts[0][k]+=dt
        ts[1][k]-=dt
        a,b=[p.capture(q.tolist(),48) for q in ts]
        fd=(np.array(a.plate_inertia())-b.plate_inertia())/(2*step*s**5)
        return dict(same=h.same_mesh_layout(a) and h.same_mesh_layout(b),signed=error(y[k,6],fd@load),tensor=error(y[k,:6],fd))
    return dict(transpose=error(y[:,:6],j),signed=error(y[:,6],v[:,6]),reverse=error(y[:,:6],ref),jacobian=error(j,ref),physical=error(y[:,6],z[:,6]),forward=error(v[:,6],z[:,6]),g=y[:,6].tolist(),dot=v[:,6].tolist(),expected=z[:,6].tolist(),stats=h.analytical_seeding_stats(),edits=[[trial(one,k,step) for k in range(len(t))] for step in edit])
def controls():
    for row in rows('original'):
        x=programs[int(row['id'])]
        s=row['scale']
        y=make(x['id'],s,s*row['radii'],x['k'],x['split'],'tool',s*x['delta']/x['scale'],row['order'])
        ref=reference(tuple(y['theta']/np.array([s,s,1.,s])))
        yield {k:row[k] for k in ['id','scale','radii','order']},y,ref
# Independent volume quadrature for an internal capsule. At transverse
# coordinate v the capsule extends from -u to +u. Integrate that coordinate
# and Z analytically, then use a 64-point Gauss rule in the transverse angle.
def inside(t):
    r,l,a,shift,sx,sy,h,stock_x,stock_y,stock_z,tool_x,tool_y,common,final,pose=t
    c,s=a.deg2rad().cos(),a.deg2rad().sin()
    z=r*0
    vec=lambda *x:torch.stack(x)
    nodes,weights=map(t.new_tensor,np.polynomial.legendre.leggauss(64))
    q=nodes*(math.pi/2)
    u=l/2+r*q.cos()
    v=r*q.sin()
    dw=weights*math.pi*r*q.cos()*u
    tool=vec(10+shift+tool_x-stock_x-sx/2,7.5+tool_y-stock_y-sy/2,z)
    axis=vec(c,s,z)
    points=tool+v[:,None]*vec(-s,c,z)
    mass=sx*sy-dw.sum()
    centroid=-(dw@points)/mass
    cov=torch.diag(vec(sx**3*sy/12,sx*sy**3/12,mass*h*h/12))
    cov=cov-(dw*points.T)@points-(dw@(u*u/3))*torch.outer(axis,axis)-mass*torch.outer(centroid,centroid)
    C,S=pose.deg2rad().cos(),pose.deg2rad().sin()
    rotation=vec(vec(z+1,z,z),vec(z,C,-S),vec(z,S,C))
    cov=h*rotation@cov@rotation.T
    return torch.stack([cov[1,1]+cov[2,2],cov[0,0]+cov[2,2],cov[0,0]+cov[1,1],-cov[0,1],-cov[0,2],-cov[1,2]])
def variants():
    rng=random.Random(155)
    original=json.load(open('crates/solidgrad-core/tests/fixtures/slot_inertia.json'))
    p=lambda i:dict(op='param',index=i)
    def tr(k,x,y,z):return dict(op='translate',target=k,x=x,y=y,z=z)
    def shared():return dict(op='mul',a=p(12),b=const(1.25))
    for i in range(24):
        # Vary independently, including a common shift and shifts of the result.
        t=[rng.uniform(a,b) for a,b in [(.7,1.4),(4,7),(-65,65),(-.9,.9),(19,21),(14,16),(9.7,10.3),(-.7,.7),(-.7,.7),(-.2,.2),(-.7,.7),(-.7,.7),(-25,25),(-10,10),(-65,65)]]
        tool=deepcopy(original['nodes'][:3])
        tool.extend([tr(2,p(10),p(11),const(0.)),tr(3,shared(),const(0.),const(0.))])
        stock=[dict(op='cube',sx=p(4),sy=p(5),sz=p(6)),tr(0,p(7),p(8),p(9)),tr(1,shared(),const(0.),const(0.))]
        nodes=[]
        for branch in ([stock,tool] if i%2 else [tool,stock]):
            base=len(nodes)
            for node in branch:
                if 'target' in node:node['target']+=base
                nodes.append(node)
            if branch is stock:a=len(nodes)-1
            else:b=len(nodes)-1
        nodes.extend([dict(op='difference',a=a,b=b),dict(op='rotate',target=8,x_deg=p(14),y_deg=const(0.),z_deg=const(0.)),tr(9,const(0.),p(13),const(0.))])
        ref=torch.autograd.functional.jacobian(inside,torch.tensor(t,dtype=torch.float64)).numpy().T
        yield dict(id=i,theta=t),dict(scale=1.,theta=t,spec=dict(num_params=len(t),nodes=nodes,output=10)),ref
if __name__=='__main__':
    for group,source in [('controls',controls),('variants',variants)]:
        for labels,x,ref in source():
            result=trial(measure_rows,x,ref,[1e-4,1e-5])
            print(json.dumps(dict(group=group,**labels,**result),allow_nan=False),flush=True)
