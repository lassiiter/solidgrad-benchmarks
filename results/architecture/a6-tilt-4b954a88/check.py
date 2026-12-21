"""Compare the signed volume and STEP face uses before and after rigid motions."""
from explore import *
import wider,hashlib
tag=sys.argv[1]
path=d/(tag+'-shape.step')
def digest(raw):return hashlib.sha256(raw.encode()).hexdigest()
def inspect(p,r):
    p.export_step([r],path)
    raw=path.read_text()
    assert raw.encode()==p.capture([r],circle_segments=32).export_step_bytes()
    shell=re.compile(r"CLOSED_SHELL\('', \((#\d+), (#\d+), (#\d+)\)\)")
    faces=shell.search(raw).groups()
    if tag=='old':expected=shell.sub(r"CLOSED_SHELL('', (\2, \3, \1))",raw)
    else:expected=raw
    # All three outward-facing definitions and the same five edges,
    # each traversed once per direction. The generator has both uses
    # on the wall. Both caps use their respective semicircles in reverse.
    assert raw.count('ADVANCED_FACE(')==3
    assert len(re.findall(r"ADVANCED_FACE\('', \(#\d+\), #\d+, .T.\);",raw))==3
    uses=re.findall(r"ORIENTED_EDGE\('', \*, \*, (#\d+), \.(T|F)\.\);",raw)
    assert len(uses)==10
    assert sorted(u for u,t in uses if t=='T')==sorted(u for u,t in uses if t=='F')
    assert len(set(u for u,t in uses))==5
    return dict(file=digest(raw),rotated=digest(expected),faces=faces,uses=uses,seam='SEAM_CURVE' in raw,extrusion='SURFACE_OF_LINEAR_EXTRUSION' in raw)
def record(i,p,r,h,delta,angles,move_first):
    out=inspect(p,r)
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    def step(shape):return dict(volume=shape.Volume(),orientation=[(f.geomType(),f.wrapped.Orientation().name) for f in shape.Faces()])
    seq=[step(a)]
    v=a
    if not move_first:v=v.translate(tuple(-x for x in delta));seq.append(step(v))
    for k,angle in enumerate(angles):
        if angle:
            v=v.rotate((0.,0.,0.),tuple(1. if j==k else 0. for j in range(3)),-angle)
            seq.append(step(v))
    if move_first:v=v.translate(tuple(-x for x in delta));seq.append(step(v))
    if i in (26,32): (d/f'{tag}-{i}.step').write_bytes(path.read_bytes())
    return dict(i=i,r=r,h=h,delta=delta,angles=angles,move_first=move_first,valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()),seq=seq,relative=abs(v.Volume()/(math.pi*r*r*h)-1),center=math.dist(v.Center().toTuple(),(0.,0.,h/2)),**out)
for i,(x,angle,order) in enumerate(cases()):
    p,delta=make(x,angle,order)
    print(json.dumps(record(i,p,3.,8.,delta,(angle,0.,0.),order=='move')),flush=True)
for i,r,h,delta,angles in wider.cases():
    m=sg.Model()
    c=m.cylinder(m.param('r',r),h)
    if not i%2:c=c.translate(*delta)
    c=c.rotate(*angles)
    if i%2:c=c.translate(*delta)
    print(json.dumps(record(i+196,m.compile(c),r,h,delta,angles,not i%2)),flush=True)
