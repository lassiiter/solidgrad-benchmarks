"""Localize the 27 discrepancies with the same GProp settings and fixed input controls."""
from pathlib import Path
import re
from decimal import Decimal
import json,sys,tempfile,numpy as np
import cadquery as cq
from design import make
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import measure
d=Path(__file__).parent
def rows(f):return map(json.loads,open(d/(f+'.jsonl')))
refs={tuple(z['theta']):z for z in rows('control')}
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'part.step'
    for x,y in zip(rows('programs'),rows('after'),strict=True):
        if y.get('direct',{}).get('properties',0)<=1e-8:continue
        theta=x['theta']
        s=x['scale']
        dx=x['x']
        p=sg.Program.from_json(json.dumps(x['spec']))
        path.write_bytes(p.export_step_bytes(theta))
        part=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals()).translate((-dx,0.,0.))
        ref=np.array(refs[tuple(theta)]['values'])
        def check(part,scale):
            val=np.array(measure(part)['values'])/np.array([scale**i for i in [3,4,4,4]+[5]*6])
            err=abs(val-ref)/np.maximum(1.,abs(ref))
            return dict(values=val.tolist(),errors=err.tolist(),max=err.max(),worst=int(err.argmax()))
        original=check(part,s)
        assert abs(original['max']-y['direct']['properties'])<1e-14
        rescaled=check(part.scale(1/s),1.)
        # Seek effects due to world-coordinate import. Shift the serialized
        # 3-D positions before reading with exact decimal subtraction.
        raw=path.read_text()
        assert 'PCURVE(' not in raw
        def origin(m):
            coord=Decimal(m[2])-Decimal(dx)
            return m[1]+format(coord,'.20E')+','
        shifted,n=re.subn(r"(CARTESIAN_POINT\('', *\()([-+0-9.E]+),",origin,raw)
        assert n==raw.count('CARTESIAN_POINT(') and n>0
        path.write_text(shifted)
        try:
            test=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
            shifted_result=dict(valid=test.isValid(),solids=len(test.Solids()),**check(test,s))
        except Exception as e:shifted_result=dict(error=str(e))
        local=make(x['id'],s,0.,x['k'],x['split'],x['order'],x['delta'],'before')
        q=sg.Program.from_json(json.dumps(local['spec']))
        try:
            path.write_bytes(q.export_step_bytes(theta))
            test=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
            control=dict(valid=test.isValid(),solids=len(test.Solids()),**check(test,s))
        except Exception as e:control=dict(error=str(e))
        print(json.dumps(dict(shifted=shifted_result,local=control,id=x['id'],scale=s,x=dx,place=x['place'],ref=ref.tolist(),original=original,rescaled=rescaled)),flush=True)
