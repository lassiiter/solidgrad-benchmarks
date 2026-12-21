"""Independent projected intervals and section rates, plus OCCT Boolean controls."""
from pathlib import Path
import json, math,sys,torch,numpy as np
import oracle
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import trial,error
d=Path(__file__).parent
def compare(s,v):
    y=oracle.measure(s)
    return dict(valid=y['valid'],solids=y['solids'],faces=len(s.Faces()),mouth=y['mouth'],
                values=error(y['values'],v[:10]),bounds=error(y['bounds'],[0,0,0,20,15,10]))
seen=set()
for x in map(json.loads,open(d/'input.jsonl')):
    key=tuple(x['theta'])
    if key in seen:continue
    seen.add(key)
    t=torch.tensor(key,dtype=torch.float64)
    y=oracle.section(t)
    j=torch.autograd.functional.jacobian(oracle.section,t)
    yy=oracle.section(t,64)
    jj=torch.autograd.functional.jacobian(lambda z:oracle.section(z,64),t)
    print(json.dumps(dict(theta=key,values=y[:10].tolist(),mouth=y[10:].tolist(),jac=j[:10].tolist(),motion=j[10:].tolist(),
          quad=error(y,yy),quad_jac=error(j,jj),occt=trial(lambda:compare(oracle.solid(t),y)))),flush=True)
