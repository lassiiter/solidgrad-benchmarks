"""Boundary quadrature on ruled faces from the OCCT pcurves, with signed divergence contributions."""
from inputs import *
from OCP.BRepAdaptor import BRepAdaptor_Curve,BRepAdaptor_Curve2d
from OCP.TopAbs import TopAbs_FORWARD, TopAbs_REVERSED
from OCP.gp import gp_Pnt,gp_Pnt2d,gp_Vec,gp_Vec2d
from functools import cache
@cache
def rule(n):
    t,w=np.polynomial.legendre.leggauss(n)
    return (1.+t)*.5,.5*w
def sign(x):return 1 if x.wrapped.Orientation()==TopAbs_FORWARD else -1
def eval_uv(pc,t):
    p,v=gp_Pnt2d(),gp_Vec2d()
    pc.D1(float(t),p,v)
    return p.X(),p.Y(),v.X()
def knots(pc):
    a,b=pc.FirstParameter(),pc.LastParameter()
    if pc.GetType().name.endswith('BSplineCurve'):
        bs=pc.BSpline()
        return [a]+[bs.Knot(i+1) for i in range(bs.NbKnots()) if a<bs.Knot(i+1)<b]+[b]
    return [a,b]
def boundary(pc,n):
    q,w=rule(n)
    k=knots(pc)
    t=np.concatenate([a+(b-a)*q for a,b in zip(k,k[1:])])
    weights=np.concatenate([(b-a)*w for a,b in zip(k,k[1:])])
    u,v,du=np.array([eval_uv(pc,x) for x in t]).T
    return u,v,-du*weights
def surface(m,u,v):
    p,x,y=gp_Pnt(),gp_Vec(),gp_Vec()
    m.D1(float(u),v,p,x,y)
    return p.Coord(),x.Coord(),y.Coord()
M=np.array([10.,7.5,5.])
inds=np.triu_indices(3)
def face_terms(m,pieces,s,n,v0,center):
    u,v,w=np.concatenate([np.array(boundary(pc,n))*np.array([1.,1.,direction])[:,None] for pc,direction in pieces],axis=1)
    # Planes, cylinders and linear extrusions are affine along V.
    p,du,dv=np.array([surface(m,x,v0) for x in u]).transpose(1,0,2)
    q=p/s-center
    h=(v-v0)/s
    b=h[:,None]*dv
    weights=np.cross(du,dv)*(w*h/s)[:,None]
    # (q+t*b).normal is constant on this ruling. Integrate 1, x and xx^T exactly in t.
    j=np.sum(q*weights,axis=1)
    z=q+b/2
    tensor=z.T@(j[:,None]*z)+b.T@(j[:,None]*b)/12
    return np.r_[weights.sum(0),sum(j)/3,j@z/4,tensor[inds]/5]
def properties(terms,center):
    v=terms[3];m=terms[4:7]
    A=np.zeros((3,3));A[inds]=terms[7:];A[(inds[1],inds[0])]=terms[7:]
    A-=np.outer(m,m)/v
    return np.r_[v,m+center*v,A[1,1]+A[2,2],A[0,0]+A[2,2],A[0,0]+A[1,1],-A[0,1],-A[0,2],-A[1,2]]
def gprops(a,s):
    g=GProp_GProps();BRepGProp.VolumeProperties_s(a.wrapped,g,1e-14)
    m=g.MatrixOfInertia()
    return np.array([g.Mass()/s**3]+[v*g.Mass()/s**4 for v in g.CentreOfMass().Coord()]+[m.Value(i,j)/s**5 for i,j in [(1,1),(2,2),(3,3),(1,2),(1,3),(2,3)]])
def errors(vals,ref):
    return (vals-ref)/np.maximum(1.,abs(ref))
def evaluate(x,a,n=32):
    s=x['scale']
    ref=np.array(refs[tuple(x['theta'])]['values'])
    edges=a.Edges()
    uses=[[] for _ in edges]
    faces=[]
    totals=np.zeros((4,13))
    for j,f in enumerate(a.Faces()):
        assert f.geomType() in ('PLANE','CYLINDER','EXTRUSION')
        m=BRepAdaptor_Surface(f.wrapped)
        v0=m.FirstVParameter()
        v1=(v0+m.LastVParameter())/2
        forward=cq.Shape.cast(f.wrapped.Oriented(TopAbs_FORWARD))
        pieces=[]
        for e in forward.Edges():
            ei=edges.index(e)
            c=BRepAdaptor_Curve(e.wrapped);pc=BRepAdaptor_Curve2d(e.wrapped,forward.wrapped)
            assert abs(c.FirstParameter()-pc.FirstParameter())<1e-10 and abs(c.LastParameter()-pc.LastParameter())<1e-10
            t=np.linspace(c.FirstParameter(),c.LastParameter(),17)
            xyz=np.array([c.Value(t0).Coord() for t0 in t])
            uvw=np.array([m.Value(*pc.Value(t0).Coord()).Coord() for t0 in t])
            gap=np.linalg.norm(xyz-uvw,axis=1)/s
            uses[ei].append((dict(face=j,orientation=sign(f)*sign(e),pc=pc.GetType().name.split('_')[-1],ends=max(gap[0],gap[-1]),inside=max(gap[1:-1])),uvw))
            pieces.append((pc,sign(e)*sign(f)))
        terms=np.array([face_terms(m,pieces,s,r,v,center) for r,v,center in ((n,v1,M),(n//2,v1,M),(n,v0,M),(n,v1,np.zeros(3)))])
        totals+=terms
        faces.append(dict(kind=f.geomType(),sign=sign(f),terms=terms[0].tolist(),quad=max(abs(terms[0]-terms[1])),base=max(abs(terms[0]-terms[2]))))
    seams=[]
    for e,((u,A),(v,B)) in zip(edges,uses,strict=True):
        assert u['orientation']==-v['orientation']
        delta=np.linalg.norm(A-B,axis=1)/s
        seams.append(dict(edge=e.geomType(),uses=[u,v],ends=max(delta[0],delta[-1]),inside=max(delta[1:-1])))
    P=[properties(r,M if j<3 else np.zeros(3)) for j,r in enumerate(totals)]
    occt=gprops(a,s)
    out=dict(faces=faces,seams=seams,closure=totals[0,:3].tolist(),values=P[0].tolist(),reference=ref.tolist(),occt=occt.tolist())
    for k,z in zip(['flux','half','base','origin','gprop'],P+[occt]):out[k]=errors(z,ref).tolist()
    return out
def study(x,items):
    p=sg.Program.from_json(json.dumps(x['spec']))
    w=items['world']
    for g in [48,128]:assert p.capture(x['theta'],g).export_step_bytes()==w.encode()
    a=shape(w)
    b=a.translate((-x['x'],0.,0.))
    return dict(id=x['id'],sha=hashlib.sha256(w.encode()).hexdigest(),scale=x['scale'],dx=x['x'],step_pcurves=w.count('= PCURVE('),valid=a.isValid() and b.isValid(),world=evaluate(x,b),local=evaluate(x,shape(items['local'])))
if __name__=='__main__':
    for x,items in inputs():
        r=study(x,items)
        print(json.dumps(r,allow_nan=False),flush=True)
