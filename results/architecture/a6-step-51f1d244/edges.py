"""Hold the curve and placement fixed, measure import before and after."""
import json,random,sys,math,tempfile,hashlib
from pathlib import Path
import cadquery as cq,mpmath as mp
from OCP.BRep import BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.BRepAdaptor import BRepAdaptor_Surface
from solidgrad import _solidgrad as sg
from design import make
mp.mp.dps=65
d=Path(__file__).parent
def cases():
    for x in map(json.loads,open(d/'programs.jsonl')):
        if int(x['id']) in (26,27,28,189,190,221,222,229,230,237,238,245,246):yield x
    i=0
    for s in [500.,1000.,2000.]:
        for k in [1,-1]:
            for sweep in [.4,.8,.99,1.01,1.2,2.]:
                for x in [0.,99999.,100001.]:
                    split=bool(i%2)
                    order='tool' if (i//2)%2 else 'sketch'
                    place='after' if i%3==2 else 'before'
                    yield make('n'+str(i),s,x,k,split,order,-s*sweep*1e-9*math.cos(math.pi/12),place)
                    i+=1
    rng=random.Random(145)
    for j in range(48):
        s=rng.uniform(800.,2200.)
        k=rng.choice([-1,1])
        x=rng.uniform(-1e5,1e5)
        angle=rng.uniform(7.,39.)
        a=math.radians(angle)
        delta=-s*rng.uniform(.5,1.5)*1e-9*math.cos(a)
        z=make('r'+str(j),s,x,k,bool(j%2),'tool',delta,'before' if (j//2)%2 else 'after')
        z['theta'][2:]=[angle,s*(10-k*math.sin(a)-3*math.cos(a))+delta]
        yield z
def examine(x,path):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta']
    r,span,deg,shift=map(mp.mpf,t)
    a=deg*mp.pi/180
    sweep=mp.acos(x['k']*mp.sin(a))-mp.acos((10*r-shift-span/2*mp.cos(a))/r)
    width=float(r*sweep)
    assert width>0
    z=dict(id=x['id'],scale=t[0],k=x['k'],x=x['x'],place=x['place'],split=x['split'],order=x['order'],sweep=float(sweep),width=width)
    try:
        h=p.capture(t,48)
    except Exception as e:return dict(**z,build_error=str(e))
    try:
        raw=p.export_step_bytes(t)
        z.update(hash=hashlib.sha256(raw).hexdigest(),same=h.export_step_bytes()==raw==p.capture(t,128).export_step_bytes(),chart=b'RATIONAL_B_SPLINE_CURVE' in raw)
        path.write_bytes(raw)
        a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
        f=min(a.Faces(),key=lambda f:f.Area())
        u,v,l,m=BRepTools.UVBounds_s(f.wrapped)
        es=f.Edges()
        lengths=sorted(e.Length() for e in es)
        e=max(abs(lengths[j]/width-1) for j in range(2))
        area=abs(f.Area()/(10*t[0]*width)-1)
        # Sample represented support against independently located circle.
        surf=BRepAdaptor_Surface(f.wrapped)
        points=[surf.Value(u+(v-u)*i/4,(l+m)/2) for i in range(5)]
        x0=x['x']+10*t[0]+t[3]+3*t[0]*math.cos(math.radians(t[2]))
        y0=7.5*t[0]+3*t[0]*math.sin(math.radians(t[2]))
        radial=max(abs(math.hypot(p.X()-x0,p.Y()-y0)-t[0]) for p in points)
        angles=[math.atan2(p.Y()-y0,p.X()-x0) for p in points]
        z.update(valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()),faces=len(a.Faces()),kind=f.geomType(),vertices=len(f.Vertices()),lengths=lengths,edge_error=e,area_error=area,area=f.Area(),radius_error=radial,angle=angles[-1]-angles[0],uv=[u,v,l,m],tolerance=max(BRep_Tool.Tolerance_s(e.wrapped) for e in es))
    except Exception as e:z['export_error']=repr(e)
    return z
with tempfile.TemporaryDirectory() as tmp:
    for x in cases():
        if len(sys.argv)>1 and not x["id"].startswith(sys.argv[1]):continue
        print(json.dumps(examine(x,Path(tmp)/'part.step')),flush=True)
