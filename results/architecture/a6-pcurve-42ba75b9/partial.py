"""Separate displacement across occurrence and geometry, keeping the physical-copy test."""
from trace import *
from placements import inspect_world
def study(x,z):
    dx=x['x']
    out=dict(id=x['id'])
    for f in [0.,.25,.5,.75,1.]:
        raw=shift(z['local'],dx*f)
        if f!=1.:raw=place(raw,dx*(1-f),'axis')
        a=shape(raw)
        b=a.translate((-dx,0.,0.))
        out[str(f)]=dict(phys=check(x,b),direct=inspect_world(x,a),location=a.Solids()[0].location().toTuple()[0])
    return out
if __name__=='__main__':
    for x,z in inputs():print(json.dumps(study(x,z)),flush=True)
