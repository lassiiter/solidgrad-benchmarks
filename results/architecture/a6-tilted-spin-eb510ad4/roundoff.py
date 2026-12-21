"""Probe the rounding floor using a rigid common shift and the shared spin."""
from probes import *
def check(b,n):
    t=b['theta']
    h=sg.Program.from_json(json.dumps(b['spec'])).capture(t,n)
    out={}
    for k in [2,12]:
        dt=coords(h.forward_velocities_bytes(k))
        def compare(step):
            plus,minus=t.copy(),t.copy()
            plus[k]+=step;minus[k]-=step
            a,b=[coords(h.evaluate_frozen_f64_bytes(x)) for x in [plus,minus]]
            err=float(abs((a-b)/(2.*step)-dt).max())
            return dict(error=err,absolute=err*step)
        out[k]=[trial(compare,step) for step in [1e-5,1e-4,5e-4]]
    return out
for tags,a,b in cases():
    for n in [48,128]:
        print(json.dumps(dict(**tags,n=n,placed=trial(check,b,n),local=trial(check,a,n))),flush=True)
