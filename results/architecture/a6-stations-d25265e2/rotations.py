"""Tilt the local part first and compare both outputs after the inverse rigid motion."""
from frames import *
from design import const
import random
from copy import deepcopy
rng=random.Random(1481)
path=d/'rotation.step'
for x,b in zip(programs,rows('before'),strict=True):
    if b.get('direct',{}).get('properties',0)<=1e-8:continue
    for i in range(4):
        spec=deepcopy(x['spec'])
        nodes=spec['nodes']
        shift=nodes.pop()
        angles=[rng.uniform(-90.,90.) for _ in range(3)]
        nodes.append(dict(op='rotate',x_deg=const(angles[0]),y_deg=const(angles[1]),z_deg=const(angles[2]),target=shift['target']))
        shift['target']+=1
        nodes.append(shift)
        spec['output']+=1
        p=sg.Program.from_json(json.dumps(spec))
        rec=dict(id=x['id'],angles=angles)
        try:
            raw=p.export_step_bytes(x['theta'])
            rec.update(sha=hashlib.sha256(raw).hexdigest(),same=p.capture(x['theta'],48).export_step_bytes()==raw)
            a=shape(raw.decode())
            rec.update(valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()))
            v=a.translate((-x['x'],0.,0.))
            for j,angle in enumerate(angles):
                v=v.rotate((0.,0.,0.),tuple(1. if k==j else 0. for k in range(3)),-angle)
            rec['check']=check(x,v)
        except Exception as e:rec.update(error=str(e))
        print(json.dumps(rec),flush=True)
