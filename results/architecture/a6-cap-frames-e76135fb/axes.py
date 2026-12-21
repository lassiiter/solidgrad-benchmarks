"""Move the same through cuts onto signed Y and Z axes by quarter turns."""
from frames import *
from design import const
from copy import deepcopy
for x,b in zip(programs,rows('before'),strict=True):
    if b.get('direct',{}).get('properties',0)<=1e-8:continue
    for target in [1,2]:
        for factor in [-1.,1.]:
            spec=deepcopy(x['spec'])
            nodes=spec['nodes']
            shift=nodes.pop()
            angles=[0.,0.,0.]
            j=3-target
            angles[j]=factor*(90. if target==1 else -90.)
            nodes.append(dict(op='rotate',x_deg=const(angles[0]),y_deg=const(angles[1]),z_deg=const(angles[2]),target=shift['target']))
            shift['target']+=1
            shift['x']=const(0.)
            shift['xyz'[target]]=const(factor*x['x'])
            nodes.append(shift)
            spec['output']+=1
            p=sg.Program.from_json(json.dumps(spec))
            rec=dict(id=x['id'],target=target,factor=factor,angles=angles)
            try:
                raw=p.export_step_bytes(x['theta'])
                rec.update(sha=hashlib.sha256(raw).hexdigest(),same=p.capture(x['theta'],48).export_step_bytes()==raw)
                a=shape(raw.decode())
                rec.update(valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()))
                v=a.translate(tuple(-factor*x['x'] if k==target else 0. for k in range(3)))
                v=v.rotate((0.,0.,0.),tuple(1. if k==j else 0. for k in range(3)),-angles[j])
                rec['check']=check(x,v)
            except Exception as e:rec.update(error=str(e))
            print(json.dumps(rec),flush=True)
