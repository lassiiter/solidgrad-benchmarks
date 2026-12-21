"""Vary only the rigid offset of local cuts. Freeze the analytical section, both cap loops and cut order."""
from frames import *
import random
from copy import deepcopy
rng=random.Random(148)
def inputs():
    for a,b in zip(programs,rows('before'),strict=True):
        if b.get('direct',{}).get('properties',0)<=1e-8:continue
        for k in range(8):
            x=deepcopy(a)
            # Span a decade above the distance threshold and both signs.
            x['x']=(-1 if k%2 else 1)*a['scale']*10.**rng.uniform(6.,8.)
            v=x['spec']['nodes'][-1]
            assert v['op']=='translate'
            v['x']['value']=x['x']
            yield x
for x in inputs():
    raw=export(x)
    h=sg.Program.from_json(json.dumps(x['spec'])).capture(x['theta'],48)
    assert raw.encode()==h.export_step_bytes()
    a=shape(raw)
    z=check(x,a.translate((-x['x'],0.,0.)))
    print(json.dumps(dict(id=x['id'],shift=x['x'],scale=x['scale'],sha=hashlib.sha256(raw.encode()).hexdigest(),**z)),flush=True)
