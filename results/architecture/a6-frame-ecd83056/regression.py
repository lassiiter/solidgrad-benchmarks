from pathlib import Path
from collections import defaultdict
import sys,json,gzip
d=Path(__file__).parent
a=Path('../solidgrad-benchmarks/results/architecture')
step=a/'a6-step-51f1d244';ref=a/'a6-strips-0f596bdf'
r=a/'a6-replay-dacdaf15';v=a/'a6-notch-8386d5c2';j=a/'a6-junction-c86a9091';u=a/'a6-support-f9581d7a'
paths={**{k:r/k for k in ['motion','steps','midpoint','poses','results']},'wall-regression':v/'after','tilted':v/'neighbors','junction-regression':j/'results','posed-junctions':j/'adjacent','wall':v/'wall','confirmation':a/'a6-reserved-9d742691/first','mixed':u/'after','near':ref/'near','small':ref/'small','verified':ref/'verified','verified-edits':ref/'verified-edits'}
def read(p):
    p=p.with_suffix('.jsonl')
    with p.open() if p.exists() else gzip.open(str(p)+'.gz','rt') as f:return list(map(json.loads,f))
def output(k):
    if (d/'manifest.json').exists() or (d/'mixed.jsonl.gz').exists():return d/k
    g=d.parent/'a6-inertia-frame-reg'
    if k.startswith('verified'):return d/'strips'/k
    if k=='mixed':return g/'after'
    if k in ('near','small'):return g/k
    return g/'checks'/k
def compare(k):
    old,new=read(paths[k]),read(output(k))
    assert len(new)==len(old)
    fields=defaultdict(list)
    def diff(x,y,path):
        if x==y:return
        if isinstance(x,list):
            for a,b in zip(x,y,strict=True):diff(a,b,path+'[]')
        elif isinstance(x,dict):
            assert x.keys()==y.keys(),(path,x.keys(),y.keys())
            for key in x:diff(x[key],y[key],path+'.'+key)
        else:
            assert type(x)==type(y)==float,(path,x,y)
            fields[path].append((x,y))
    diff(old,new,'')
    return dict(n=len(new),changed=sum(x!=y for x,y in zip(old,new)),fields={key:[len(p),max(abs(x) for x,y in p),max(abs(y) for x,y in p),max(abs(y-x) for x,y in p)] for key,p in fields.items()})
# No changed decision, control, native value or derivative may be hidden.
def confirm():
    import tempfile,runpy
    reduce_rows=runpy.run_path(str(paths['confirmation'].parent/'audit.py'))['reduce_rows']
    with tempfile.TemporaryDirectory() as tmp:
        here=Path(tmp)
        reduce_rows.__globals__['here']=here
        (here/'first.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in read(output('confirmation'))))
        result=reduce_rows()
        assert result['passed']
        return result
if __name__=='__main__':
    report={k:compare(k) for k in sys.argv[1:] or paths}
    for k,row in report.items():
        for field,stats in row['fields'].items():
            assert ('.step' in field or '.direct' in field) and stats[3]<1e-8,(k,field,stats)
            if k!="confirmation" and not field.endswith(".shortest"):assert stats[2]<=1e-8,(k,field,stats)
    if 'confirmation' in report:report['confirmation']['audit']=confirm()
    print(json.dumps(report,sort_keys=True,indent=2,allow_nan=False))
