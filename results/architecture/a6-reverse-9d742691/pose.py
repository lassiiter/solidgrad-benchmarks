"""Development-only stress on the final Euler placement of one fixed slot."""
from pathlib import Path
import json, itertools, sys
from validation.adocct import bench
from tests.geometry.test_plate_inertia import tensor
import solidgrad as sg
import torch

sys.path.insert(0, str(Path('../solidgrad-benchmarks/results/architecture/a6-inertia-d0023465')))
from formula import reference


def posed(cut,split):
    m = sg.Model()
    r,span,angle,shift,x,y,z = [m.param(name,value) for name,value in zip(
        ('r','span','angle','shift','x','y','z'),(1.3,5.7,25.,.32,0.,0.,0.),strict=True)]
    a = span/2.
    wire = m.sketch().move_to(-a,-r).line_to(a,-r)
    if split:
        wire.arc_to(a+r,0.,center=(a,0.))
    wire.arc_to(a,r,center=(a,0.)).line_to(-a,r)
    if split:
        wire.arc_to(-a-r,0.,center=(-a,0.))
    wire.arc_to(-a,-r,center=(-a,0.))
    tool = wire.extrude(12.).rotate(0.,0.,angle).translate(10.+shift,7.5,-1.)
    shape = m.cube(20.,15.,10.)-tool if cut else tool
    return m.compile(shape.rotate(x,y,z))


def formula(t, cut):
    # Rotation about fixed Cartesian axes, composed in kernel order.
    matrix = tensor(reference(t[:4],cut)[4:])
    x,y,z=t[4:].deg2rad()
    q = x*0.
    def row(*v):
        return torch.stack(v).reshape(3,3)
    one=q+1.
    rx=row(one,q,q, q,x.cos(),-x.sin(), q,x.sin(),x.cos())
    ry=row(y.cos(),q,y.sin(), q,one,q, -y.sin(),q,y.cos())
    rz=row(z.cos(),-z.sin(),q, z.sin(),z.cos(),q, q,q,one)
    rot=rx@ry@rz
    return rot@matrix@rot.T


for cut,split in itertools.product((False,True),repeat=2):
    p=posed(cut,split)
    for angle in [(11.,-33.,72.),(360.,0.,-180.),(-30.,90.,70.),(13.,-90.,91.),
                  (20.,89.999,-13.),(5.,-89.999,180.)]:
        t=p.initial_theta(dtype=torch.float64).detach()
        t[4:]=t.new_tensor(angle)
        t.requires_grad_()
        record=dict(cut=cut,split=split,angles=angle)
        try:
            y=lambda u:tensor(p.plate_inertia(u,shared_reverse=True,circle_segments=48))
            f=lambda u:formula(u,cut)
            jac=torch.autograd.functional.jacobian
            e=lambda a,b:float(bench.scaled(a.tolist(),b.tolist()))
            record.update(value=e(y(t),f(t)),rates=e(jac(y,t),jac(f,t)))
        except Exception as exc:
            record['error']=repr(exc)[:200]
        print(json.dumps(record,allow_nan=False),flush=True)
