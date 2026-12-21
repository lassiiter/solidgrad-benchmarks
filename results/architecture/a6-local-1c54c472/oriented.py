"""Use the same 80 Euler triples on a rigid instance. Evaluate the intended matrix at 72 digits."""
from geometry import *
import mpmath as mp
import random
mp.mp.dps=72
def rotation(angles):
    rx,ry,rz=[mp.radians(mp.mpf(x)) for x in angles]
    c,s=mp.cos,mp.sin
    A=mp.matrix([[1,0,0],[0,c(rx),-s(rx)],[0,s(rx),c(rx)]])
    B=mp.matrix([[c(ry),0,s(ry)],[0,1,0],[-s(ry),0,c(ry)]])
    C=mp.matrix([[c(rz),-s(rz),0],[s(rz),c(rz),0],[0,0,1]])
    return A*B*C
def pose(raw,R):
    def axis(k):return '('+','.join(format(float(R[i,k]),'.16E') for i in range(3))+')'
    bindings="#8006 = DIRECTION('',"+axis(0)+");\n#8007 = DIRECTION('',"+axis(2)+");\n"
    return raw.replace('#8005 = ',bindings+'#8005 = ').replace('#8004,#8001,#8002','#8004,#8007,#8006')
def distance(start,end,R,s,dx):
    assert start.keys()==end.keys()
    result={}
    for k,p in start.items():
        direction=k.endswith(('_dir','_x','_z'))
        errs=[]
        for u,v in zip(p,end[k],strict=True):
            if k.endswith('_radius'):errs.append(abs(v[0]-u[0])/s);continue
            q=R*mp.matrix(u)
            if not direction:q[0]+=dx
            errs.append(max(float(abs(a-b)) for a,b in zip(q,v))/(1. if direction else s))
        result[k]=max(errs)
    return result
def solve(x,items,j,R,angles):
    a0=shape(items['local'])
    start=extract(a0)
    dx=x['x'];s=x['scale']
    z=dict(id=x['id'],trial=j,x=dx,scale=s,angles=angles,rotation=[[float(R[i,k]) for k in range(3)] for i in range(3)])
    for mode in ['axis','assembly']:
        raw=pose(items[mode],R)
        a=shape(raw)
        solid,=a.Solids()
        loc=solid.location()
        tx=loc.wrapped.Transformation()
        mat=[[tx.Value(i,k) for k in range(1,5)] for i in range(1,4)]
        b=solid.moved(loc.inverse)
        c=a.translate((-dx,0.,0.))
        r=dict(valid=a.isValid(),shells=len(a.Shells()),matrix=mat,same=start==extract(b),leaf=check(x,b),
            world=distance(start,extract(a),R,s,dx),after_copy=distance(start,extract(c),R,s,0.))
        for k,angle in enumerate(angles):
            c=c.rotate((0.,0.,0.),tuple(1. if l==k else 0. for l in range(3)),-angle)
        r['phys']=check(x,c)
        z[mode]=r
    return z
if __name__=='__main__':
    rng=random.Random(1481)
    before=rows('before')
    for x,items in inputs():
        if before[int(x['id'])]['direct']['properties']<=1e-8:continue
        for j in range(4):
            angles=[rng.uniform(-90.,90.) for _ in range(3)]
            R=rotation(angles)
            if len(sys.argv)>1:
                for mode in ['axis','assembly']:print(json.dumps([x['id'],mode,pose(items[mode],R)]))
            else:print(json.dumps(solve(x,items,j,R,angles),allow_nan=False),flush=True)
