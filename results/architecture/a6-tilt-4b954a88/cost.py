"""Time a warm capture to STEP bytes. Record every sample and exact file identity."""
from explore import *
import hashlib,time
from solidgrad import _solidgrad
binary=hashlib.sha256(Path(_solidgrad.__file__).read_bytes()).hexdigest()
for i,(x,angle,order) in enumerate(cases()):
    if i>=40:break
    p,_=make(x,angle,order)
    h=p.capture([3.],circle_segments=32)
    payload=h.export_step_bytes()
    ns=[]
    for j in range(55):
        t=time.perf_counter_ns()
        raw=h.export_step_bytes()
        elapsed=time.perf_counter_ns()-t
        assert raw==payload
        if j>=4:ns.append(elapsed)
    print(json.dumps(dict(i=i,binary=binary,size=len(raw),file=hashlib.sha256(raw).hexdigest(),ns=ns)))
