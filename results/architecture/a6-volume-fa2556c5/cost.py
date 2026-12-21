"""Wall times of successful and refused direct exports, same input and process."""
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
def read(name):return map(json.loads,open(d/(name+'.jsonl')))
for x,a,b in zip(read('programs'),read('old-native'),read('after-native'),strict=True):
    if 'body' not in b:continue
    t=x['theta']
    ps=[lib.Program.from_json(json.dumps(x['spec'])) for lib,_ in [old,new]]
    ns=[[],[]];sha=['','']
    for i in range(13):
        for k in [i%2,1-i%2]:
            start=time.perf_counter_ns()
            try:v=ps[k].export_step_bytes(t)
            except Exception as e:
                assert k==0 and 'InvertedVolume' in str(e) and 'body' not in a
                v=None
            duration=time.perf_counter_ns()-start
            if i>=2:ns[k].append(duration)
            sig='refused' if v is None else hashlib.sha256(v).hexdigest()
            if sha[k]:assert sha[k]==sig
            sha[k]=sig
    assert (sha[0]==sha[1])==('body' in a)
    print(json.dumps(dict(id=x['id'],sha=sha,ns=ns)),flush=True)
