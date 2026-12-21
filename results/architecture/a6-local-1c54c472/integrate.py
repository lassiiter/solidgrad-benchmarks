"""Independent Green integrals over each OCCT cap, including observed off-curve vertex gaps."""
from placements import *
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopExp import TopExp
from OCP.gp import gp_Pnt
from functools import cache
@cache
def rule(n):
    t,w=np.polynomial.legendre.leggauss(n)
    return .5*(t+1),.5*w
def caps(x,a,n):
    t,w=rule(n);s=x['scale']
    def integrate(X,Y,dY):
        return np.array([w@(v*dY) for v in (X,X**2/2,X*Y,X**3/3,X**2*Y/2,X*Y**2)])
    def line(p,q):
        dx,dy=q-p
        return integrate(p[0]+dx*t,p[1]+dy*t,dy)
    def vertex(v):
        return np.array(BRep_Tool.Pnt_s(v).Coord()[:2])/s
    def arc(c,u,v):
        circle=c.Circle()
        C=np.array(circle.Location().Coord()[:2])/s
        X,Y=[np.array(g.Coord()[:2])*circle.Radius()/s for g in (circle.Position().XDirection(),circle.Position().YDirection())]
        angles=u+(v-u)*t
        co=np.cos(angles);si=np.sin(angles)
        a,b=np.array([C[k]+X[k]*co+Y[k]*si for k in [0,1]])
        return integrate(a,b,(v-u)*(Y[1]*co-X[1]*si))
    totals=defaultdict(list)
    gap=0
    for face in a.Faces():
        if face.geomType()!='PLANE':continue
        m=BRepAdaptor_Surface(face.wrapped).Plane()
        if abs(m.Axis().Direction().Z())<.99999:continue
        z=round(m.Location().Z()/s)
        terms=[]
        assert len(face.Wires())==1
        for e in face.Edges():
            c=BRepAdaptor_Curve(e.wrapped)
            u,v=c.FirstParameter(),c.LastParameter()
            A,B=(vertex(f(e.wrapped,False)) for f in (TopExp.FirstVertex_s,TopExp.LastVertex_s))
            P,Q=[np.array(c.Value(t0).Coord()[:2])/s for t0 in [u,v]]
            gap=max(gap,math.dist(A,P),math.dist(B,Q))
            value=line(A,P)+line(Q,B)
            if e.geomType()=='CIRCLE':value+=arc(c,u,v)
            else:
                assert e.geomType()=='LINE'
                value+=line(P,Q)
            terms.append(-value if e.wrapped.Orientation()==TopAbs_REVERSED else value)
        total=sum(terms)
        totals[z].append(total*np.sign(total[0]))
    assert sorted(totals)==[0,10]
    def properties(k):
        A,x,y,xx,xy,yy=sum(totals[k])
        xx-=x*x/A;yy-=y*y/A;xy-=x*y/A;zz=A*100/12
        return np.array([10*A,10*x,10*y,50*A,10*(yy+zz),10*(xx+zz),10*(xx+yy),-10*xy,0.,0.])
    return np.stack([properties(0),properties(10)]),gap
def study(x,a):
    p,gap=caps(x,a,32)
    q,_=caps(x,a,16)
    ref=np.array(refs[tuple(x['theta'])]['values'])
    err=abs(p-ref)/np.maximum(1,abs(ref))
    return dict(gap=gap,errors=err.tolist(),peak=err.max(),quad=(abs(p-q)/np.maximum(1,abs(ref))).max(),disagreement=(abs(p[1]-p[0])/np.maximum(1,abs(ref))).max())
def run_caps(x,items):
    u=shape(items['local'])
    w=shape(items['world'])
    p=shape(items['axis'])
    dx=x['x']
    undo=lambda a:a.translate((-dx,0.,0.))
    inv=p.moved(p.Solids()[0].location().inverse)
    return dict(id=x['id'],local=study(x,u),world=study(x,undo(w)),placed=study(x,undo(p)),back=study(x,undo(u.translate((dx,0.,0.)))),inverse=study(x,inv),
        rebuilt=check(x,cq.Compound.makeCompound(inv.Solids())))
if __name__=='__main__':
    for x,items in inputs():
        print(json.dumps(run_caps(x,items),allow_nan=False),flush=True)
