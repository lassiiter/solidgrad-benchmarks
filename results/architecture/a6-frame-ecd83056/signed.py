"""Single tilted cylinder at world offsets. Exercise the reference seam in OCCT."""
import cadquery as cq
import solidgrad as sg
import math,json,tempfile
from pathlib import Path
def check(path,dx,angle,order):
    m=sg.Model()
    r=m.param('r',3.)
    c=m.cylinder(r,8.)
    d=(dx,-2*dx,3*dx)
    if order=='move': c=c.translate(*d)
    c=c.rotate(angle,0.,0.)
    if order=='turn': c=c.translate(*d)
    p=m.compile(c)
    p.export_step([3.],path)
    raw=path.read_bytes()
    same=p.capture([3.],circle_segments=32).export_step_bytes()==raw
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    y=a
    if order=='turn':y=y.translate(tuple(-k for k in d))
    if angle:y=y.rotate((0.,0.,0.),(1.,0.,0.),-angle)
    if order=='move':y=y.translate(tuple(-k for k in d))
    return dict(valid=a.isValid(),solids=len(a.Solids()),faces=len(a.Faces()),seam=raw.count(b'SEAM_CURVE('),same=same,signed=y.Volume(),volume=abs(y.Volume()/(72*math.pi)-1),center=math.dist(y.Center().toTuple(),(0.,0.,4.)))
with tempfile.TemporaryDirectory() as t:
    for dx in [0.,1e7,1e8,1e9]:
        for angle in [0.,31.,-31.,73.,90.]:
            for order in ['move','turn']:
                try:a=check(Path(t)/'s.step',dx,angle,order)
                except Exception as e:a=dict(error=str(e))
                print(json.dumps(dict(x=dx,angle=angle,order=order,**a)),flush=True)
