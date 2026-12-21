"""Measure each imported circular boundary on its own extrusion, with no proximity matching."""
from frames import *
from OCP.BRepAdaptor import BRepAdaptor_Curve
for x,q,r in zip(programs,rows('pre-stations'),rows('before'),strict=True):
    if q==r:continue
    shape0=shape(export(x))
    result=[]
    for f in shape0.Faces():
        if f.geomType()!='EXTRUSION':continue
        support=BRepAdaptor_Surface(f.wrapped).BasisCurve().Circle()
        xyz=support.Location().Coord()[:2]
        radius=support.Radius()
        for edge in f.Edges():
            if edge.geomType()!='CIRCLE':continue
            curve=BRepAdaptor_Curve(edge.wrapped).Circle()
            result.append(dict(radius=radius,dr=abs(curve.Radius()-radius),dc=math.dist(curve.Location().Coord()[:2],xyz)))
    print(json.dumps(dict(id=x['id'],rims=result)),flush=True)
