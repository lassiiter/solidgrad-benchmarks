"""Matched losses on a fixed slot with redundant radius and shift inputs."""
from time import perf_counter_ns as clock
import json
import sys
import solidgrad as sg
import torch


def program(count, depth):
    m = sg.Model()
    params = [m.param(f'p{k}', 0.) for k in range(count)]
    r = 1. + sum(params)
    w = m.sketch().move_to(-3.,-r).line_to(3.,-r)
    w.arc_to(3.,r,center=(3.,0.)).line_to(-3.,r)
    w.arc_to(-3.,-r,center=(-3.,0.))
    tool = w.extrude(12.).rotate(0.,0.,23.).translate(10.3,7.5,-1.)
    for j in range(depth):
        tool = tool.translate(params[j%count]*(j+1)/depth,0.,0.)
    return m.compile(m.cube(20.,15.,10.)-tool)


def sample(p, t, shared):
    cap = p.capture(t,circle_segments=48)
    a = t.new_tensor([.3,-.7,.4,-.2,.8,-.5])
    b = t.new_tensor([1.]*6)
    y = p.plate_inertia(t, pre_captured=cap, circle_segments=48, shared_reverse=shared)
    start = clock()
    g, = torch.autograd.grad(y,t,a,retain_graph=True)
    mid = clock()
    h, = torch.autograd.grad(y,t,b)
    finish = clock()
    return torch.stack([g,h]), [(mid-start)/1000,(finish-mid)/1000]


def measure(p, t):
    rows = []
    worst = 0.
    for i in range(32):
        a,b = [(i%2==0), (i%2!=0)]
        one, two = sample(p,t,a), sample(p,t,b)
        old, new = (two, one) if a else (one, two)
        err = float(((new[0]-old[0]).abs()/old[0].abs().clamp_min(1.)).max())
        assert err<1e-8
        worst = max(worst,err)
        if i>=2:
            rows.append(dict(reverse_first=a,columns=old[1],reverse=new[1]))
    return dict(worst=worst,pairs=rows)


if __name__ == '__main__':
    for n,depth in [(1,0),(4,0),(16,0),(64,0),(1,16),(1,64),(4,64),(16,64),(64,64)]:
        p = program(n,depth)
        t = p.initial_theta(dtype=torch.float64)
        row = dict(tag=f'params-{n}-depth-{depth}',cut=True,split=False)
        if '--input' in sys.argv:
            row.update(spec=json.loads(p.spec_json),theta=t.tolist())
        else:
            row.update(measure(p,t))
        print(json.dumps(row, allow_nan=False),flush=True)
