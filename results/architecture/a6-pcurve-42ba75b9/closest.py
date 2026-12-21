"""Map imported vertices, faces and uses back to STEP IDs after the physical inverse."""
from trace import *
from OCP.TopExp import TopExp
from links_uv import run as join
from placements import inspect_world
from geometry import extract
def peak(vals):return max(abs(x) for x in vals)
def fit(path,t,p,lo,hi):
    # Near-coincident curves. Local bounded closest point, with both endpoints checked separately.
    best=math.dist(path(t),p)
    for i in range(7):
        q,dir=path(t,True)
        delta=sum((a-b)*c for a,b,c in zip(p,q,dir))/sum(c*c for c in dir)
        t1=min(hi,max(lo,t+delta))
        if t1==t:break
        d=math.dist(path(t1),p)
        if d>=best:break
        best=d;t=t1
    return min(best,math.dist(path(lo),p),math.dist(path(hi),p))
class Path3:
    def __init__(self,c):self.c=c
    def __call__(self,t,d=False):
        if not d:return self.c.Value(t).Coord()
        p,v=gp_Pnt(),gp_Vec()
        self.c.D1(t,p,v)
        return p.Coord(),v.Coord()
class Lift:
    def __init__(self,m,c):self.m=m;self.c=c
    def __call__(self,t,d=False):
        if not d:return self.m.Value(*self.c.Value(t).Coord()).Coord()
        p,v=gp_Pnt2d(),gp_Vec2d()
        self.c.D1(t,p,v)
        a,b=v.Coord()
        q,x,y=surface(self.m,*p.Coord())
        return q,tuple(a*u+b*w for u,w in zip(x,y))
def distances(A,B,t,s):
    p=[A(x) for x in t];q=[B(x) for x in t]
    delta=[math.dist(u,v)/s for u,v in zip(p,q)]
    ab=[fit(B,x,u,t[0],t[-1])/s for x,u in zip(t,p)]
    ba=[fit(A,x,v,t[0],t[-1])/s for x,v in zip(t,q)]
    return dict(ends=delta[::len(t)-1],inside=max(delta[1:-1]),ab=max(ab),ba=max(ba),inner=max(ab[1:-1]+ba[1:-1]))
def inspect(x,w,a):
    ent,ref,pos,faces,edges=parse(w)
    dx=np.array([x['x'],0.,0.])
    s=x['scale']
    labels={};u=defaultdict(list);loops=[]
    for e in a.Edges():
        ends=np.array([cq.Vertex(f(e.wrapped,False)).toTuple() for f in [TopExp.FirstVertex_s,TopExp.LastVertex_s]])
        diff={k:np.max(abs((p-dx)-ends))/s for k,(p,_,_) in edges.items()}
        k=min(diff,key=diff.get)
        assert diff[k]==0 and k not in labels.values(),(x['id'],k,diff[k])
        labels[e]=k
    assert len(labels)==len(edges)
    for j,f in enumerate(a.Faces()):
        m=BRepAdaptor_Surface(f.wrapped)
        forward=cq.Shape.cast(f.wrapped.Oriented(TopAbs_FORWARD))
        which=set.intersection(*[set(k for k,_,_ in faces[labels[e]]) for e in f.Edges()])
        i,=which
        starts={};ends={}
        for e in forward.Edges():
            k=labels[e]
            (surf,sense),=[(sf,o) for fi,sf,o in faces[k] if fi==i]
            pc=BRepAdaptor_Curve2d(e.wrapped,forward.wrapped)
            path=Lift(m,pc)
            orientation=sign(f)*sign(e)
            assert orientation==sense,(x['id'],i,k,sense,orientation)
            lo,hi=pc.FirstParameter(),pc.LastParameter()
            coords=[path(lo),path(hi)]
            va,vb=ref(k)[:2][::orientation]
            starts[va]=coords[::orientation][0]
            ends[vb]=coords[::orientation][1]
            u[k].append((i,surf,orientation,path))
        assert starts.keys()==ends.keys() and len(starts)==len(f.Edges())
        loops.append(dict(face=i,index=j,kind=f.geomType(),gap={v:math.dist(starts[v],ends[v])/s for v in starts}))
    rec=[]
    for e,k in labels.items():
        c=BRepAdaptor_Curve(e.wrapped)
        A=Path3(c)
        t=np.linspace(c.FirstParameter(),c.LastParameter(),17).tolist()
        ends,(kind,p,axis,r),cid=edges[k]
        ends=ends-dx;p=p-dx
        if kind=='line':
            written=[p,p+r*axis]
        else:
            def circle(end):
                uv=(axis@(end-p))[:2]
                return p+r*(unit(uv)@axis[:2])
            written=[circle(end) for end in ends]
        assert e.geomType()==('LINE' if kind=='line' else 'CIRCLE')
        def vertex(z):return [math.dist(q,v)/s for q,v in zip(z,ends)]
        xyz=[A(t[0]),A(t[-1])]
        uses=[]
        for i,sf,o,B in sorted(u[k]):
            assert abs(B.c.FirstParameter()-t[0])<1e-10 and abs(B.c.LastParameter()-t[-1])<1e-10
            uses.append(dict(face=i,surface=sf,orientation=o,pc=B.c.GetType().name.split('_')[-1],
                vertex=vertex([B(t[0]),B(t[-1])]),**distances(A,B,t,s)))
        (_,_,o,B),(_,_,q,C)=sorted(u[k])
        assert o==-q
        rec.append(dict(edge=k,curve=cid,kind=kind,writer=vertex(written),inverse=vertex(xyz),
            change=[math.dist(a,b)/s for a,b in zip(written,xyz)],uses=uses,**distances(B,C,t,s)))
    return dict(loops=loops,edges=sorted(rec,key=lambda r:r['edge']))
def record(x,w):
    a=shape(w);b=a.translate((-x['x'],0.,0.))
    return dict(sha=hashlib.sha256(w.encode()).hexdigest(),direct=inspect_world(x,a),inverse=check(x,b),inspection=inspect(x,w,b),flux=evaluate(x,b),joined=join(x,w)),extract(b)
if __name__=='__main__':
    for x,items in inputs():
        if 'few' in sys.argv and x['id'] not in selected:continue
        v=dict(id=x['id'])
        for m in ['base','wall']:
            raw=traces(items['world'],m)
            v[m],a=record(x,raw)
            if m=='base':base=a
            else:v['changed']=[k for k in a if sorted(base[k])!=sorted(a[k])]
        print(json.dumps(v,allow_nan=False),flush=True)
