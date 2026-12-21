from pathlib import Path
import json,sys,torch
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-mixed-afae0450')
from oracle import section,solid,measure
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,trial
seen=set()
for x in map(json.loads,open(Path(__file__).with_name('programs.jsonl'))):
    t=tuple(x['theta'])
    if t in seen:continue
    seen.add(t)
    s=x['scale']
    u=torch.tensor([t[0]/s,t[1]/s,t[2],t[3]/s],dtype=torch.float64)
    v=section(u,64)
    def check():
        q=measure(solid(u))
        return dict(valid=q['valid'],solids=q['solids'],volume=error(q['values'][0],v[0]),properties=error(q['values'],v[:10]))
    print(json.dumps(dict(theta=t,values=v[:10].tolist(),mouth=v[10:].tolist(),quad=error(section(u),v),occt=trial(check))),flush=True)
