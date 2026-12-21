"""Wider regular edits with fixed penetration and a final rigid pose."""
import json, math, sys, random, tempfile
from pathlib import Path
import numpy as np
import torch, solidgrad as sg
import cadquery as cq
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,coords,mesh

def check(s,file):
    m=sg.Model()
    r,length,angle,offset,tilt=[m.param(k,s[k]) for k in ['r','length','angle','offset','tilt']]
    x,y=s['axis']
    a=length/2.
    path=m.sketch().move_to(-a,-r).line_to(a,-r)
    if s['split']:path.arc_to(a+r,0.,center=(a,0.))
    path.arc_to(a,r,center=(a,0.)).line_to(-a,r)
    if s['split']:path.arc_to(-a-r,0.,center=(-a,0.))
    path.arc_to(-a,-r,center=(-a,0.))
    cutter=path.extrude(12.).rotate(0.,0.,angle).translate(10.+x*offset,7.5+y*offset,-1.)
    p=m.compile((m.cube(20.,15.,10.)-cutter).rotate(tilt,-23.,37.))
    t=p.initial_theta(dtype=torch.float64)
    u=t.detach().clone()
    u[2:]=u.new_tensor(s['edit'])
    u.requires_grad_()
    n=s['n']
    h=p.capture(t,circle_segments=n)
    fresh=p.capture(u,circle_segments=n)
    out=dict(layout=h.same_mesh_layout(fresh),mesh=mesh(fresh),stats=fresh.analytical_seeding_stats())
    for k,f in [('positions',h.evaluate_frozen_f64_bytes),('normals',h.evaluate_frozen_normals_f64_bytes)]:
        try:
            a=coords(f(u.tolist()))
            b=coords(fresh.vertices_f64_bytes() if k=='positions' else fresh.corner_normals_f64_bytes())
            out[k]=error(a,b) if out['layout'] else 'layout changed'
        except sg.SolidGradError as e:out[k]=repr(e)[:180]
    r,length,angle,offset,tilt=u
    d=(10. if x else 7.5)-offset-length/2*(x*angle.deg2rad().cos()+y*angle.deg2rad().sin())
    b=((r-d)*(r+d)).sqrt()
    expected=3000.-10.*(math.pi*r*r+2*r*length-r*r*torch.atan2(b,d)+d*b)
    ref,=torch.autograd.grad(expected,u)
    v=p.plate_moments(u,circle_segments=n,pre_captured=fresh)[0]
    dv,=torch.autograd.grad(v,u)
    out.update(value=error(v.item(),expected.item()),rates=error(dv.tolist(),ref.tolist()))
    file.write_bytes(fresh.export_step_bytes())
    obj=cq.Compound.makeCompound(cq.importers.importStep(str(file)).vals())
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(obj.wrapped,props,1e-14)
    out.update(valid=obj.isValid(),solids=len(obj.Solids()),step=error(props.Mass(),expected.item()))
    return out

def cases():
    rng=random.Random(139202)
    for side,axis in enumerate(([1,0],[0,1],[-1,0],[0,-1])):
        for split in [False,True]:
            for sign in [-1.,1.]:
                for gap in [-7e-6,7e-6,-2e-5,2e-5]:
                    r=rng.uniform(.8,1.55)
                    length=rng.uniform(3.5,6.5)
                    d=r-r*10**rng.uniform(-4.,-2.)
                    tilt=rng.uniform(-18.,18.)
                    def move(g):
                        a=sign*math.acos((d-g)/r)
                        return 90.*side+math.degrees(a),(10. if axis[0] else 7.5)-d-length/2*math.cos(a)
                    angle,offset=move(0)
                    yield dict(axis=axis,r=r,length=length,angle=angle,offset=offset,split=split,
                               tilt=tilt,gap=gap,edit=[*move(gap),tilt+.02],n=48 if abs(gap)<1e-5 else 128)
with tempfile.TemporaryDirectory() as folder:
    for s in cases():
        try:r=check(s,Path(folder)/'moved.step')
        except Exception as e:r=dict(failure=repr(e)[:250])
        print(json.dumps(dict(spec=s,**r),allow_nan=False),flush=True)
