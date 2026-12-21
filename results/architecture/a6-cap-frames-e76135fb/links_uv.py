"""Diagnostic only. Connect consecutive trim endpoints in each parameter plane."""
from flux import *
from OCP.TopExp import TopExp
class Link:
    name='Line'
    def __init__(self,a,b):self.a=a;self.d=b-a
    def D1(self,t,p,v):
        p.SetCoord(*(self.a+t*self.d));v.SetCoord(*self.d)
    def FirstParameter(self):return 0.
    def LastParameter(self):return 1.
    def GetType(self):return self
def run(x,raw):
    s=x['scale']
    a=shape(raw).translate((-x['x'],0.,0.))
    ref=np.array(refs[tuple(x['theta'])]['values'])
    totals=np.zeros((4,13));log=[]
    for f in a.Faces():
        m=BRepAdaptor_Surface(f.wrapped)
        forward=cq.Shape.cast(f.wrapped.Oriented(TopAbs_FORWARD))
        pieces=[];links=[]
        starts={};ends={}
        for e in forward.Edges():
            pc=BRepAdaptor_Curve2d(e.wrapped,forward.wrapped)
            pieces.append((pc,sign(e)*sign(f)))
            t=[pc.FirstParameter(),pc.LastParameter()][::sign(e)]
            for fn,u,target in zip([TopExp.FirstVertex_s,TopExp.LastVertex_s],t,[starts,ends]):
                v=cq.Vertex(fn(e.wrapped,True))
                assert v not in target
                target[v]=np.array(pc.Value(u).Coord())
        assert starts.keys()==ends.keys()
        gap=0.
        for key,A in ends.items():
            B=starts[key]
            d=math.dist(m.Value(*A).Coord(),m.Value(*B).Coord())/s
            gap=max(gap,d)
            if m.IsUPeriodic():assert abs(A[0]-B[0])<m.UPeriod()/2
            if not np.array_equal(A,B):links.append((Link(A,B),sign(f)))
        v0=m.FirstVParameter();v1=.5*(v0+m.LastVParameter())
        base=np.array([face_terms(m,pieces,s,32,v,M) for v in (v0,v1)])
        corrected=np.array([face_terms(m,pieces+links,s,32,v,M) for v in (v0,v1)])
        log.append(dict(kind=f.geomType(),links=len(links),gap=gap,base=peak(base[1]-base[0]),joined=peak(corrected[1]-corrected[0])))
        totals+=np.concatenate([base,corrected])
    err=[errors(properties(z,M),ref) for z in totals]
    return dict(id=x['id'],faces=log,before=err[1].tolist(),after=err[3].tolist(),closure=totals[3,:3].tolist(),sensitivity=peak(err[0]-err[1]),joined_sensitivity=peak(err[2]-err[3]))
def peak(x):return max(map(abs,x))
if __name__=='__main__':
    for x,items in inputs():print(json.dumps(run(x,items['world']),allow_nan=False),flush=True)
