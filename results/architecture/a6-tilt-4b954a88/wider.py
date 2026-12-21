"""Out-of-plane controls. Vary all Euler angles, placement directions and dimensions."""
from explore import *
def cases():
    rng=random.Random(14701)
    for i in range(240):
        r=rng.uniform(1.,10.)
        h=rng.uniform(2.,30.)
        scale=10**rng.uniform(7.,9.)
        delta=tuple(scale*rng.uniform(-3.,3.) for _ in range(3))
        angles=tuple(rng.uniform(-180,180) for _ in range(3))
        yield i,r,h,delta,angles
def run(path,raw,angles,delta,i,r,h):
    path.write_text(raw)
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    y=a
    if i%2:y=y.translate(tuple(-k for k in delta))
    for k in (0,1,2):y=y.rotate((0.,0.,0.),tuple(1. if j==k else 0. for j in range(3)),-angles[k])
    if not i%2:y=y.translate(tuple(-k for k in delta))
    return dict(valid=a.isValid(),solids=len(a.Solids()),faces=len(a.Faces()),pre=a.Volume(),signed=y.Volume(),relative=abs(y.Volume()/(math.pi*r*r*h)-1),center=math.dist(y.Center().toTuple(),(0.,0.,h/2)))
def measure(row,tag):
    i,r,h,delta,angles=row
    m=sg.Model()
    c=m.cylinder(m.param('r',r),h)
    if not i%2:c=c.translate(*delta)
    c=c.rotate(*angles)
    if i%2:c=c.translate(*delta)
    p=m.compile(c)
    path=d/(tag+'.step')
    p.export_step([r],path)
    raw=path.read_text()
    result=dict(i=i,r=r,h=h,delta=delta,angles=angles,same=raw.encode()==p.capture([r],circle_segments=32).export_step_bytes(),seam='SEAM_CURVE' in raw)
    for key,s in [('actual',raw),('planes',re.sub(r"CLOSED_SHELL\('', \((#\d+), (#\d+), (#\d+)\)\)",r"CLOSED_SHELL('', (\2, \3, \1))",raw))]:
        if key=='planes' and tag!='old':continue
        try:result[key]=run(path,s,angles,delta,i,r,h)
        except Exception as e:result[key]=dict(error=str(e))
    return result
if __name__=='__main__':
    for row in cases():
        try:res=measure(row,sys.argv[1])
        except Exception as e:res=dict(i=row[0],error=str(e))
        print(json.dumps(res),flush=True)
