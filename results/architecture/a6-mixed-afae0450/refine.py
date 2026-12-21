"""Angle step refinement on the two worst continuous comparisons."""
from pathlib import Path
import json,sys,math
import numpy as np
import mpmath as mp
from solidgrad import _solidgrad as sg
mp.mp.dps=60
d=Path(__file__).parent
def solid(r,l,angle,shift):
    # A left semicircle plus a trapezoid of width A + B*v.
    t=mp.radians(angle)
    c,s=mp.cos(t),mp.sin(t)
    x,y=10+shift-l*c/2,mp.mpf('7.5')-l*s/2
    A,B=(20-x)/c,s/c
    mass=mp.pi*r*r/2+2*r*A
    u=-2*r**3/3+r*A**2+r**3*B*B/3
    v=2*r**3*B/3
    uu=mp.pi*r**4/8+2*r*A**3/3+2*r**3*A*B**2/3
    vv=mp.pi*r**4/8+2*r**3*A/3
    uv=2*r**3*A*B/3
    f=c*u-s*v
    g=s*u+c*v
    area=300-mass
    mx=3000-mass*x-f
    my=2250-mass*y-g
    xx=40000-mass*x*x-2*x*f-c*c*uu-s*s*vv+2*c*s*uv-mx*mx/area
    yy=22500-mass*y*y-2*y*g-s*s*uu-c*c*vv-2*c*s*uv-my*my/area
    xy=22500-mass*x*y-x*g-y*f-c*s*(uu-vv)-(c*c-s*s)*uv-mx*my/area
    zz=area*100/12
    return [10*area,10*mx,10*my,50*area,10*(yy+zz),10*(xx+zz),10*(xx+yy),-10*xy,0,0]
def evaluate(x):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta']
    r,l,a,offset=map(mp.mpf,t)
    exact=lambda u:solid(r,l,u,offset)
    ref=[mp.diff(lambda u:exact(u)[k],a) for k in range(10)]
    h=p.capture(t,128)
    rates=h.plate_moments_jacobian()[2]+h.plate_inertia_jacobian()[2]
    def props(angle):
        q=p.capture([t[0],t[1],angle,t[3]],128)
        assert q.same_mesh_layout(h)
        return np.array(q.plate_moments()+q.plate_inertia())
    out=[]
    for step in [1e-3,1e-4,1e-5,1e-6,1e-7,1e-8]:
        plus,minus=t[2]+step,t[2]-step
        u,v=props(plus),props(minus)
        central=(u-v)/(2*step)
        errs=abs(central-rates)/np.maximum(1.,np.abs(rates))
        k=int(errs.argmax())
        m,b=exact(mp.mpf(plus))[k],exact(mp.mpf(minus))[k]
        out.append(dict(step=step,k=k,error=float(errs[k]),native=rates[k],central=central[k],exact=float(ref[k]),
             high=float((m-b)/(2*step)),plus=u[k],minus=v[k],ulps=[float((z-q)/math.ulp(z)) for z,q in [(u[k],m),(v[k],b)]]))
    return dict(id=x['id'],max_rate_error=max(float(abs(y-z)/max(1,abs(z))) for y,z in zip(rates,ref)),samples=out)
for x in map(json.loads,open(d/'input.jsonl')):
    if x['id'] in ['35_-1.25_1_sketch','-35_-1.25_0_tool']:
        print(json.dumps(evaluate(x),allow_nan=False))
