"""Keep placement fixed when changing quadrature, then move only the reference frame."""
from explore import *
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
path=d/'measure.step'
def measures(a,v):
    out={'default':a.Volume()/v-1}
    for eps in (1e-7,1e-12,1e-14):
        props=GProp_GProps()
        hint=BRepGProp.VolumeProperties_s(a.wrapped,props,eps)
        out[str(eps)]=dict(error=props.Mass()/v-1,estimate=hint)
    return out
for row in map(json.loads,open(d/'new.jsonl')):
    r=row['r'];h=row['h'];v=math.pi*r*r*h
    if all(abs(st['volume']/v-1)<=1e-6 for st in row['seq']):continue
    m=sg.Model()
    c=m.cylinder(m.param('r',r),h)
    delta=row['delta'];angles=row['angles'];first=row['move_first']
    if first:c=c.translate(*delta)
    c=c.rotate(*angles)
    if not first:c=c.translate(*delta)
    m.compile(c).export_step([r],path)
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    shapes=[a]
    if not first:shapes.append(shapes[-1].translate(tuple(-k for k in delta)))
    for k,angle in enumerate(angles):
        if angle:shapes.append(shapes[-1].rotate((0.,0.,0.),tuple(1. if j==k else 0. for j in range(3)),-angle))
    if first:shapes.append(shapes[-1].translate(tuple(-k for k in delta)))
    states=[]
    for j,(s,st) in enumerate(zip(shapes,row['seq'],strict=True)):
        assert s.Volume()==st['volume']
        if j and j+1<len(shapes) and abs(s.Volume()/v-1)<=1e-6:continue
        # The center is only a convenient point close to the object.
        # The reference volume is unchanged by any rigid translation.
        rec=dict(j=j,actual=measures(s,v),near=measures(s.translate(tuple(-x for x in s.Center().toTuple())),v))
        states.append(rec)
    print(json.dumps(dict(i=row['i'],states=states)),flush=True)
