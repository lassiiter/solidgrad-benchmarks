"""Alternate native builds on the same machine, timing gradient paths separately."""
from compare import *
import importlib.util,time,sys,hashlib
import numpy as np
def bind(name,path):
    p=next(Path(path).glob('_solidgrad*.so'))
    spec=importlib.util.spec_from_file_location(name+'._solidgrad',p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m,hashlib.sha256(p.read_bytes()).hexdigest()
pair=[bind('baseline',Path(sys.argv[1])/'solidgrad'),bind('candidate','python/solidgrad')]
assert pair[0][1]!=pair[1][1]
for i,row in enumerate(cases()):
    for n in [48,128]:
        t=row['theta']
        p=[lib.Program.from_json(json.dumps(row['spec'])) for lib,_ in pair]
        handles=[program.capture(t,n) for program in p]
        assert handles[0].vertices_f64_bytes()==handles[1].vertices_f64_bytes()
        w=(np.sin(np.arange(handles[0].num_vertices*3)*.31)/handles[0].num_vertices).tobytes()
        times=[[],[]]
        for k in range(15):
            first=(k+i)%2
            for j in [first,1-first]:
                a=time.perf_counter_ns()
                h=p[j].capture(t,n)
                b=time.perf_counter_ns()
                v=h.forward_velocities_bytes(2)
                c=time.perf_counter_ns()
                g=h.backward_bytes(w)[0]
                e=time.perf_counter_ns()
                if k>=4:times[j].append([b-a,c-b,e-c])
                del h
        print(json.dumps(dict(id=row['id'],n=n,sha=[z[1] for z in pair],ns=times)),flush=True)
