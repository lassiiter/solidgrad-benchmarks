from pathlib import Path
import math,json,re,random,sys
import cadquery as cq
import solidgrad as sg
d=Path(__file__).parent
def cases():
    for x in (0.,1e7,1e8,1e9):
        for angle in (0.,31.,-31.,73.,90.):
            for order in ('move','turn'):yield x,angle,order
    for x in (1e8,-1e8,1e9,-1e9):
        for ang in [30.99,31.01,72.99,73.01,-73.,31.,73.]:
            for order in ('move','turn'):yield x,ang,order
    gen=random.Random(147)
    for i in range(100):yield gen.choice([-1,1])*10**gen.uniform(7,9),gen.uniform(-180,180),gen.choice(['move','turn'])
def make(x,angle,order):
    m=sg.Model()
    c=m.cylinder(m.param('r',3.),8.)
    delta=(x,-2*x,3*x)
    if order=='move':c=c.translate(*delta)
    c=c.rotate(angle,0.,0.)
    if order=='turn':c=c.translate(*delta)
    return m.compile(c),delta
def variants(raw):
    yield 'base',raw
    if not 'EXTRUSION' in raw:return
    if not 'SEAM_CURVE' in raw:
        extra=(d/'1000000000.0_31.0_move.step').read_text().split('#27 =')[1].split('#42 =')[0]
        extra=re.sub(r'#(\d+)',lambda m:'#'+str(int(m[1])+100) if int(m[1])>=27 else m[0],extra)
        seam=raw.replace("#27 = EDGE_CURVE('', #21, #22, #26", "#127 ="+extra+"#27 = EDGE_CURVE('', #21, #22, #141")
    else:seam=raw
    cyl=lambda f:f.replace("SURFACE_OF_LINEAR_EXTRUSION('', #8, #10)","CYLINDRICAL_SURFACE('', #7, 3.)")
    yield 'seam',seam
    yield 'cyl',cyl(raw)
    yield 'cyl_seam',cyl(seam)
    for label,s in [('cap',raw),('cap_seam',seam)]:
        yield label,re.sub(r"CLOSED_SHELL\('', \((#\d+), (#\d+), (#\d+)\)\)",r"CLOSED_SHELL('', (\2, \3, \1))",s)
def run(path,raw,angle,delta,order):
    path.write_text(raw)
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    pre=a.Volume()
    y=a
    if order=='turn':y=y.translate(tuple(-k for k in delta))
    if angle:y=y.rotate((0.,0.,0.),(1.,0.,0.),-angle)
    if order=='move':y=y.translate(tuple(-k for k in delta))
    return dict(valid=a.isValid(),solids=len(a.Solids()),faces=len(a.Faces()),pre=pre,signed=y.Volume(),center=math.dist(y.Center().toTuple(),(0.,0.,4.)))
def ok(r):
    return r.get('valid') and r['solids']==1 and abs(r['signed']/(72*math.pi)-1)<=1e-6 and r['center']<1e-5
if __name__=='__main__':
    # Reuse a reference trace at height zero. The local axis and reference
    # in the diagnostic set all arise from rotating the same capped cylinder.
    template,_=make(1e9,31.,'move')
    template.export_step([3.],d/'1000000000.0_31.0_move.step')
    for i,(x,angle,order) in enumerate(cases()):
        p,delta=make(x,angle,order)
        p.export_step([3.],d/'raw.step');raw=(d/'raw.step').read_text()
        rec=dict(i=i,x=x,angle=angle,order=order,has_seam='SEAM_CURVE' in raw)
        for tag,v in variants(raw):
            try:rec[tag]=run(d/'temp.step',v,angle,delta,order)
            except Exception as e:rec[tag]=dict(error=str(e))
        print(json.dumps(rec),flush=True)
