"""Independent cross-section integration along the slot axis."""
import sys,json,tempfile,math
from pathlib import Path
import numpy as np
import torch
import cadquery as cq
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-wall-955e49f1')
from control import solid,measure
d=Path(__file__).parent

def section(t,n=32):
    r,l,angle,shift=t
    a=angle.deg2rad()
    c,s=a.cos(),a.sin()
    x=10+shift
    gap=20-x-l*c/2
    beta=torch.acos(gap/r)
    # In the cutter frame v=r sin q. Right cap x=20 at cos(q+a)=gap/r.
    # Keep the portion of each longitudinal interval inside the stock.
    lo,hi=t.new_tensor([-math.pi/2,math.pi/2])
    roots=(-a-beta,-a+beta)
    points=[lo]+[q for q in roots if lo+1e-12<q<hi-1e-12]+[hi]
    mouth=[]
    for side,q in zip([-1,1],roots):
        if lo+1e-12<q<hi-1e-12:
            y=7.5+l*s/2+side*torch.sqrt((r-gap)*(r+gap))
        else:
            y=7.5+(20-x)*s/c+side*r/c
        mouth.append(y)
    nodes,weights=map(t.new_tensor,np.polynomial.legendre.leggauss(n))
    area,mx,my,xx,xy,yy=300.,3000.,2250.,40000.,22500.,22500.
    for q0,q1 in zip(points,points[1:]):
        q=(q0+q1+(q1-q0)*nodes)/2
        v=r*q.sin()
        u0=-l/2-r*q.cos()
        u1=torch.minimum(l/2+r*q.cos(),(20-x+v*s)/c)
        assert torch.all(u0<u1)
        u=(u0+u1)/2
        vx=(u1-u0)**2/12
        px=x+c*u-s*v
        py=7.5+s*u+c*v
        w=(u1-u0)*weights*(q1-q0)/2*r*q.cos()
        area=area-w.sum()
        mx=mx-w@px
        my=my-w@py
        xx=xx-w@(px**2+vx*c*c)
        xy=xy-w@(px*py+vx*c*s)
        yy=yy-w@(py**2+vx*s*s)
    xx=xx-mx*mx/area
    xy=xy-mx*my/area
    yy=yy-my*my/area
    zz=area*100/12
    z=t.new_zeros(())
    return torch.stack([10*area,10*mx,10*my,50*area,10*(yy+zz),10*(xx+zz),10*(xx+yy),-10*xy,z,z,*mouth])

def reference(theta,path):
    t=torch.tensor(theta,dtype=torch.float64)
    v=section(t)
    j=torch.autograd.functional.jacobian(section,t)
    v2=section(t,64)
    j2=torch.autograd.functional.jacobian(lambda t:section(t,64),t)
    def err(a,b):return float(((a-b).abs()/b.abs().clamp(min=1)).max())
    s=solid(t)
    cq.exporters.export(s,str(path))
    imp=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    return dict(theta=theta,values=v[:10].tolist(),mouth=v[10:].tolist(),
                jac=j[:10].tolist(),motion=j[10:].tolist(),quad=err(v,v2),quad_jac=err(j,j2),
                original=measure(s),exchange=measure(imp))
if __name__=='__main__':
    seen=set()
    with tempfile.TemporaryDirectory() as tmp:
        for row in map(json.loads,open(d/'input.jsonl')):
            k=tuple(row['theta'])
            if k in seen:continue
            seen.add(k)
            print(json.dumps(reference(row['theta'],Path(tmp)/'control.step'),allow_nan=False),flush=True)
