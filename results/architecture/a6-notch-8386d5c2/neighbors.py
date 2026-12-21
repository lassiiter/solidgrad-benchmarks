"""Development controls in each stock direction with a final rigid pose."""
import json
import math
import random
import tempfile
from pathlib import Path

import cadquery as cq
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
import numpy as np
import torch
import solidgrad as sg


def evaluate(s, file):
    m = sg.Model()
    r, length, angle, offset = [m.param(k, s[k]) for k in ('r','span','angle','offset')]
    x,y = s['axis']
    a = length/2.
    path = m.sketch().move_to(-a,-r).line_to(a,-r)
    if s['split']:
        path.arc_to(a+r,0.,center=(a,0.))
    path.arc_to(a,r,center=(a,0.)).line_to(-a,r)
    if s['split']:
        path.arc_to(-a-r,0.,center=(-a,0.))
    path.arc_to(-a,-r,center=(-a,0.))
    cutter = path.extrude(12.).rotate(0.,0.,angle).translate(10.+x*offset,7.5+y*offset,-1.)
    p=m.compile((m.cube(20.,15.,10.)-cutter).rotate(13.,-23.,37.))
    t=p.initial_theta(dtype=torch.float64)
    h=p.capture(t,circle_segments=48)
    volume = p.plate_moments(t,circle_segments=48,pre_captured=h)[0]
    dv,=torch.autograd.grad(volume,t)
    r, length, turn, offset = t
    u = turn.deg2rad()
    d = (10. if x else 7.5)-offset-length/2*(x*u.cos()+y*u.sin())
    b = ((r-d)*(r+d)).sqrt()
    expected = 3000.-10.*(math.pi*r*r+2*r*length-r*r*torch.atan2(b,d)+d*b)
    de,=torch.autograd.grad(expected,t)
    load=t.new_tensor([.3,-.7,.4,-.2,.8,-.5])
    rate = h.plate_inertia_pullback(load.tolist())
    columns = t.new_tensor(h.plate_inertia_jacobian()) @ load
    file.write_bytes(h.export_step_bytes())
    solid=cq.Compound.makeCompound(cq.importers.importStep(str(file)).vals())
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped,props,1e-14)
    def error(a,b):
        return float(np.max(abs(np.asarray(a)-np.asarray(b))/np.maximum(1.,abs(np.asarray(b)))))
    return dict(valid=solid.isValid(), solids=len(solid.Solids()),step=error(props.Mass(),expected.item()),
                value=error(volume.item(),expected.item()),rates=error(dv.tolist(),de.tolist()),
                adjoint=error(rate,columns.tolist()), stats=h.analytical_seeding_stats())


if __name__=='__main__':
    rng=random.Random(137305)
    with tempfile.TemporaryDirectory() as folder:
        for side,axis in enumerate([[1,0],[0,1],[-1,0],[0,-1]]):
            for j in range(12):
                r=rng.uniform(.75,1.8)
                span=rng.uniform(3.,6.5)
                turn=rng.uniform(-29.,29.)
                penetration=r*10**rng.uniform(-4.,-1.)
                offset=(10. if axis[0] else 7.5)-r-span/2*math.cos(math.radians(turn))+penetration
                s=dict(axis=axis,r=r,span=span,angle=90.*side+turn,offset=offset,split=bool(j%2))
                try:
                    out=evaluate(s,Path(folder)/'shape.step')
                except Exception as e:
                    out=dict(failure=repr(e)[:320])
                print(json.dumps(dict(spec=s,**out),allow_nan=False),flush=True)
