"""Alternate two extension builds in one process. Emit native input in heap mode."""
from probes import *
import importlib.util,time
def bind(name,path):
    p=next(Path(path).glob('_solidgrad*.so'))
    spec=importlib.util.spec_from_file_location(name+'._solidgrad',p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m,hashlib.sha256(p.read_bytes()).hexdigest()
heap='heap' in sys.argv
if not heap:
    pair=[bind('baseline',Path(sys.argv[1])/'solidgrad'),bind('candidate','python/solidgrad')]
    assert pair[0][1]!=pair[1][1]
for i,(tags,a,b) in enumerate(cases()):
    if heap:
        for j,x in enumerate([a,b]):
            print(json.dumps(dict(i=2*i+j,spec=x['spec'],theta=x['theta'])))
        continue
    p=[lib.Program.from_json(json.dumps(b['spec'])) for lib,_ in pair]
    for n in [48,128]:
        times=[[],[]]
        for k in range(15):
            first=(i+k)%2
            for j in (first,1-first):
                start=time.perf_counter_ns()
                h=p[j].capture(b['theta'],n)
                made=time.perf_counter_ns()
                h.forward_velocities_bytes(2)
                end=time.perf_counter_ns()
                if k>=4:times[j].append([made-start,end-made])
                del h
        print(json.dumps(dict(index=i,n=n,**tags,sha=[z[1] for z in pair],ns=times)),flush=True)
