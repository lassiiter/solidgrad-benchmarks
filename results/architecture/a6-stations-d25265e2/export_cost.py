"""Run once per binary per round. Warm captures before timing export to bytes."""
import json,time,sys,hashlib
from pathlib import Path
if len(sys.argv)>1:sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from solidgrad import _solidgrad as sg
d=Path(__file__).parent
identity=hashlib.sha256(Path(sg.__file__).read_bytes()).hexdigest()
for x in map(json.loads,open(d/'programs.jsonl')):
    if int(x['id']) not in (66,72,74,80,82,88,90,96,98,104,106,112,114,120,122,128,320,322,328,330,334,336):continue
    p=sg.Program.from_json(json.dumps(x['spec']))
    h=p.capture(x['theta'],48)
    raw=h.export_step_bytes()
    ns=[]
    for i in range(35):
        start=time.perf_counter_ns()
        r=h.export_step_bytes()
        duration=time.perf_counter_ns()-start
        assert r==raw
        if i>=4:ns.append(duration)
    print(json.dumps(dict(id=x['id'],extension=identity,sha256=hashlib.sha256(raw).hexdigest(),size=len(raw),ns=ns)))
