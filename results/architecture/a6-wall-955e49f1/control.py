"""Reference for a single transverse exit through the right stock face."""
from pathlib import Path
import json
import math
import sys
import tempfile

import cadquery as cq
import torch
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

sys.path.insert(0, '../solidgrad-benchmarks/results/architecture/a6-inertia-d0023465')
from formula import reference, indices


def center(t):
    _, span, angle, shift = t
    a = angle.deg2rad()
    return 10+shift+span/2*a.cos(), 7.5+span/2*a.sin()


def values(t):
    # Full removal overcuts the stock. Add back the circular segment
    # outside x=20 and combine the two centroidal tensors about its center.
    full = reference(t, True)
    r = t[0]
    x, y = center(t)
    d = 20-x
    if d > r:
        return full
    assert 0 < d < r and abs(t[2].deg2rad()) + torch.acos(d/r) < math.pi/2
    b = ((r-d)*(r+d)).sqrt()
    beta = torch.atan2(b, d)
    # Section moments about the center of the right semicircle.
    area = r*r*beta - d*b
    first = 2*b**3/3
    xx = (r**4*beta-d*b*(d*d-b*b))/4
    yy = (3*r**4*beta-4*r*r*d*b+d*b*(d*d-b*b))/12
    m = 10*area
    v = full[0]+m
    mx = full[1]+m*x+10*first
    my = full[2]+m*y
    cx, cy = mx/v, my/v
    vx, vy = full[1]/full[0]-cx, full[2]/full[0]-cy
    u, w = x-cx, y-cy
    sx = full[0]*vx*vx + 10*xx + 20*first*u + m*u*u
    sy = full[0]*vy*vy + 10*yy + m*w*w
    xy = full[0]*vx*vy + 10*first*w + m*u*w
    sz = m*100/12
    return torch.stack([v, mx, my, 5*v, full[4]+sy+sz, full[5]+sx+sz,
                        full[6]+sx+sy, full[7]-xy, full[8], full[9]])


def mouth(t):
    x, y = center(t)
    r = t[0]
    d = 20-x
    b = ((r-d)*(r+d)).sqrt()
    return torch.stack([y-b, y+b])


def boundary_rate(t):
    # Whole profile area rate minus the exposed arc's outward flux.
    r, length, angle, _ = t.tolist()
    d = 20-float(center(t)[0])
    a = math.radians(angle)
    b = math.sqrt(max(0., (r-d)*(r+d)))
    return [-20*(math.pi*r+length-r*math.atan2(b, d)), -20*r+10*b*math.cos(a),
            -10*b*length*math.sin(a)*math.pi/180, 20*b]


def solid(t):
    r, length, angle, shift = t.tolist()
    a = length/2
    tool = (cq.Workplane('XY').moveTo(-a, -r).lineTo(a, -r)
            .threePointArc((a+r, 0.), (a, r)).lineTo(-a, r)
            .threePointArc((-a-r, 0.), (-a, -r)).close().extrude(12.).val()
            .rotate((0., 0., 0.), (0., 0., 1.), angle).translate((10.+shift, 7.5, -1.)))
    return cq.Solid.makeBox(20., 15., 10.).cut(tool)


def measure(s):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(s.wrapped, props, 1e-14)
    m = props.MatrixOfInertia()
    v = props.Mass()
    vertical = []
    for edge in s.Edges():
        pts = [p.toTuple() for p in edge.Vertices()]
        if (len(pts) == 2 and edge.geomType() == 'LINE'
                and all(abs(x-20) < 1e-7 and 0.1 < y < 14.9 for x,y,z in pts)
                and abs(abs(pts[1][2]-pts[0][2])-10) < 1e-7):
            vertical.append(pts[0][1])
    box = s.BoundingBox()
    return dict(valid=s.isValid(), solids=len(s.Solids()), mouth=sorted(vertical),
                bounds=[box.xmin, box.ymin, box.zmin, box.xmax, box.ymax, box.zmax],
                values=[v]+[v*p for p in props.CentreOfMass().Coord()]
                    +[m.Value(i+1, j+1) for i, j in indices])


def evaluate(row, path):
    t = torch.tensor(row['theta'], dtype=torch.float64)
    x, y = center(t)
    cross = x + t[0] > 20
    s = solid(t)
    cq.exporters.export(s, str(path))
    imported = cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    return dict(theta=t.tolist(), values=values(t).tolist(),
                jac=torch.autograd.functional.jacobian(values, t).tolist(), flux=boundary_rate(t),
                mouth=mouth(t).tolist() if cross else [],
                motion=torch.autograd.functional.jacobian(mouth, t).tolist() if cross else [],
                original=measure(s), exchange=measure(imported))


if __name__ == '__main__':
    seen = set()
    with tempfile.TemporaryDirectory() as folder:
        for line in sys.stdin:
            row = json.loads(line)
            key = tuple(row['theta'])
            if key in seen or abs(float(center(torch.tensor(key, dtype=torch.float64))[0])+key[0]-20) < 1e-5:
                continue
            seen.add(key)
            try:
                out = evaluate(row, Path(folder)/'control.step')
            except Exception as e:
                out = dict(theta=key, failure=repr(e)[:360])
            print(json.dumps(out, allow_nan=False), flush=True)
