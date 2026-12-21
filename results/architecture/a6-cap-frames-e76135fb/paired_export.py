"""Interleave both native export paths in one process, with separate module identities."""
import importlib.util,sys,hashlib,time,json
from pathlib import Path
d=Path(__file__).parent
def module(name,path):
    p=next(Path(path).glob('_solidgrad*.so'))
    spec=importlib.util.spec_from_file_location(name+'._solidgrad',p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m,hashlib.sha256(p.read_bytes()).hexdigest()
old=module('baseline',Path(sys.argv[1])/'solidgrad')
new=module('candidate','python/solidgrad')
assert old[1]!=new[1]
ids=[x['id'] for x in map(json.loads,open(d/'supports-new.jsonl'))]
for x in map(json.loads,open(d/'programs.jsonl')):
    if x['id'] not in ids:continue
    captures=[m.Program.from_json(json.dumps(x['spec'])).capture(x['theta'],48) for m,identity in [old,new]]
    raw=[h.export_step_bytes() for h in captures]
    for j in range(6):
        times=[[],[]]
        for i in range(36):
            first=(j+i)%2
            for k in [first,1-first]:
                h=captures[k]
                t=time.perf_counter_ns()
                data=h.export_step_bytes()
                duration=time.perf_counter_ns()-t
                assert data==raw[k]
                if i>=5:times[k].append(duration)
        print(json.dumps(dict(id=x['id'],trial=j,sha=[hashlib.sha256(v).hexdigest() for v in raw],extensions=[old[1],new[1]],ns=times)))
