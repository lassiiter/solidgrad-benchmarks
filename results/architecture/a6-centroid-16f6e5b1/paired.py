"""Paired builds. Each cached measurement averages 20 calls."""
from study import *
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
for i,(x,old) in enumerate(zip(controls(),rows('original'),strict=True)):
    if 'signed' not in old:continue
    _,x,_=x
    if heap:
        print(json.dumps(dict(i=i,spec=x['spec'],theta=x['theta'])))
        continue
    p=[lib.Program.from_json(json.dumps(x['spec'])) for lib,_ in pair]
    t=x['theta']
    w=load.tolist()
    times=[[],[]]
    for k in range(15):
        f=(i+k)%2
        for j in (f,1-f):
            a=time.perf_counter_ns()
            h=p[j].capture(t,48)
            b=time.perf_counter_ns()
            if j==0 and not isinstance(old['signed'],float):
                try:h.plate_inertia_pullback(w)
                except Exception as e:assert 'inertia pullback requires' in str(e)
                else:raise AssertionError()
                val=[b-a]
            else:
                h.plate_inertia_pullback(w)
                c=time.perf_counter_ns()
                for _ in range(20):h.plate_inertia_pullback(w)
                e=time.perf_counter_ns()
                h.plate_inertia_jacobian()
                end=time.perf_counter_ns()
                value=p[j].capture(t,48,2,None,False)
                created=time.perf_counter_ns()
                value.plate_inertia()
                queried=time.perf_counter_ns()
                assert value.plate_inertia()==h.plate_inertia()
                del value
                val=[b-a,c-b,(e-c)/20,end-e,created-end,queried-end]
            if k>=4:times[j].append(val)
            del h
    print(json.dumps(dict(i=i,sha=[z[1] for z in pair],ns=times)),flush=True)
