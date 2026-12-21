"""Measure serialized vertex round trips and reader drift in model units."""
from placed import *
from diagnose import replace,points
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRep import BRep_Tool
def stage(x,c,path):
    s=x['scale'];dx=x['x']
    raw=export(x)
    text={int(k):points(v) for k,v in re.findall(r'^#(\d+) = (CARTESIAN_POINT.*);',raw,re.M)}
    keys=list(map(int,re.findall(r"VERTEX_POINT\('', #(\d+)\)",raw)))
    assert len(keys)>=len(c['vertices'])
    # write_points and write_vertices both traverse the native vertex store.
    pts=np.array([text[k] for k in keys[:len(c['vertices'])]])
    native=np.array(c['vertices'])
    err=abs(pts-native)
    assert err.max()<1e-5
    path.write_text(raw)
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    measured=np.array([v.toTuple() for v in a.Vertices()])
    def gap(a,b):return float(np.linalg.norm(a[:,None,:]-b,axis=2).min(axis=1).max())
    rims=abs(np.array(replace(raw,dx,False,False)[1]))
    supports=[e['arc'] for f in c['caps'] for e in f['rim'] if e['arc']]
    plane=[];center=[];radius=[];gen=[]
    for f in a.Faces():
        surf=BRepAdaptor_Surface(f.wrapped)
        if f.geomType()=='PLANE' and abs(surf.Plane().Axis().Direction().Z())>.999999:
            z=surf.Plane().Location().Z()
            plane.append(min(abs(z),abs(z-10*s)))
        if f.geomType()=='CYLINDER' and supports:
            circ=surf.Cylinder()
            cx,cy,_=circ.Location().Coord()
            u,v,r=min(supports,key=lambda c:math.hypot(c[0]-cx,c[1]-cy))
            center.append(math.hypot(cx-u,cy-v))
            radius.append(abs(circ.Radius()-r))
    for edge in a.Edges():
        p,q=edge.startPoint(),edge.endPoint()
        if abs(p.z-q.z)>5*s:gen.append(math.hypot(p.x-q.x,p.y-q.y))
    b=a.translate((-dx,0.,0.))
    val=np.array(measure(b)['values'])/np.array([s**i for i in [3,4,4,4]+[5]*6])
    ref=np.array(refs[tuple(x['theta'])]['values'])
    return dict(id=x['id'],n=len(native),rounded=int((err.max(axis=1)>0).sum()),max_abs=err.max(),normalized=err.max()/s,
        raw_to_read=gap(measured,pts),native_to_read=gap(measured,native),cap=max(plane,default=None),generators=len(gen),
        drift=max(gen,default=None),cylinders=len(center),center=max(center,default=None),radius=max(radius,default=None),
        fit=rims.max() if len(rims) else None,tolerance=max(BRep_Tool.Tolerance_s(e.wrapped) for e in a.Edges()),
        errors=(abs(val-ref)/np.maximum(1,abs(ref))).tolist(),size=len(raw))
if __name__=='__main__':
    for x,c in zip(programs,rows('caps'),strict=True):
        if 'caps' in c:print(json.dumps(stage(x,c,d/'stage.step')),flush=True)
