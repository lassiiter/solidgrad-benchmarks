"""Inspect actual OCCT subshapes, including trim parameter endpoints and surface frames."""
from inputs import *
from OCP.BRepAdaptor import BRepAdaptor_Curve
from decimal import Decimal, getcontext
from collections import defaultdict
getcontext().prec=75
def extract(a):
    out=defaultdict(list)
    def point(name,p):out[name].append(p.Coord())
    def frame(name,c):
        point(name,c.Location())
        point(name+'_x',c.Position().XDirection())
        point(name+'_z',c.Position().Direction())
        if hasattr(c,'Radius'):out[name+'_radius'].append([c.Radius()])
    def curve(name,c,kind):
        if kind=='CIRCLE':frame(name+'_circle',c.Circle())
        elif kind=='LINE':
            point(name+'_line',c.Line().Location())
            point(name+'_dir',c.Line().Direction())
        elif kind=='BSPLINE':
            spline=c.BSpline()
            for i in range(spline.NbPoles()):point(name+'_pole',spline.Pole(i+1))
        else:raise ValueError(kind)
    for v in a.Vertices():out['vertex'].append(v.toTuple())
    for e in a.Edges():
        c=BRepAdaptor_Curve(e.wrapped)
        curve('trim',c,e.geomType())
        for u in [c.FirstParameter(),c.LastParameter()]:point('endpoint',c.Value(u))
    for f in a.Faces():
        m=BRepAdaptor_Surface(f.wrapped)
        kind=f.geomType()
        if kind=='PLANE':frame('plane',m.Plane())
        elif kind=='CYLINDER':frame('cylinder',m.Cylinder())
        elif kind=='EXTRUSION':
            c=m.BasisCurve()
            curve('wall',c,c.GetType().name.split('_')[-1].upper().replace('CURVE',''))
            point('wall_dir',m.Direction())
        elif kind=='BSPLINE':
            spline=m.BSpline()
            for i in range(spline.NbUPoles()):
                for j in range(spline.NbVPoles()):point('wall_pole',spline.Pole(i+1,j+1))
        else:raise ValueError(kind)
    return dict(out)
def compare(start,end,s,dx=0.):
    # The writer can change surface kinds between origin and far world files.
    result={}
    for k,p in start.items():
        if len(p)!=len(end.get(k,[])):continue
        same=k.endswith(('_radius','_dir','_x','_z'))
        scale=1. if same and not k.endswith('_radius') else s
        errs=[];outside=0
        for u,v in zip(p,end[k],strict=True):
            expected=Decimal(u[0]) if same else Decimal(u[0])+Decimal(dx)
            errs.append(max(abs(float(Decimal(v[0])-expected)),*(abs(a-b) for a,b in zip(u[1:],v[1:])),0.))
            outside+=int(float(expected)!=v[0] or u[1:]!=v[1:])
        result[k]=dict(n=len(p),different=sum(x>0 for x in errs),peak=max(errs)/scale,beyond=outside)
    return result
if __name__=='__main__':
    for x,a in inputs():
        if x['id'] not in ('66','336'):continue
        u=extract(shape(a['local']))
        print(x['id'],u.keys())
        for k in ('axis','world'):
            q=shape(a[k])
            v=extract(q)
            print(k,{key:z['peak'] for key,z in compare(u,v,x['scale'],x['x']).items() if z['peak']})
