"""All controls, failures and independent errors. Also works on compressed data."""
from pathlib import Path
from statistics import median
import gzip,json,sys
d=Path(__file__).parent
def rows(name):
    file=d/(name+'.jsonl')
    with (file.open() if file.exists() else gzip.open(str(file)+'.gz','rt')) as stream:
        return list(map(json.loads,stream))
def stats(v):
    v=list(v)
    return dict(n=len(v),median=median(v),peak=max(v))
def aggregate(group):
    assert all(x['stats']['boolean_provenance_steps']>0 and not x['stats']['local_probe_steps'] and not x['stats']['full_fallback_params'] for x in group)
    out={k:dict(**stats(x[k] for x in group),miss=sum(x[k]>=1e-8 for x in group)) for k in 'transpose signed reverse jacobian physical forward'.split()}
    for j,step in enumerate(['1e-4','1e-5']):
        edits=[r for x in group for r in x['edits'][j]]
        ok=[r for r in edits if 'signed'in r]
        out[step]=dict(all=len(edits),failed=len(edits)-len(ok),different=sum(not r['same'] for r in ok),signed=stats(r['signed'] for r in ok),tensor=stats(r['tensor'] for r in ok))
    return out
before,after,study=map(rows,['original','reverse','study'])
assert len(before)==len(after)==192 and len(study)==216
changed=[];kept=[];fails=[];openings=[]
for i,(x,y,v) in enumerate(zip(before,after,study[:192],strict=True)):
    assert all(x[k]==y[k]==v[k] for k in ['id','scale','order','radii'])
    if 'failure' in x:
        assert x==y and v['failure']==x['failure']
        (fails if 'CadBuildError' in x['failure'] else openings).append(i)
        continue
    assert abs(y['signed']-v['signed'])<1e-11
    if x==y:kept.append(i)
    else:
        assert x['order']=='before' and x['radii']>0 and 'failure' in x['signed'] and x['stats']==y['stats']
        changed.append(i)
assert list(map(len,[changed,kept,fails,openings]))==[60,104,20,8]
assert all(after[i]['signed']<1e-8 for i in changed)
assert [v['id'] for v in after if v.get('signed',0)>=1e-8]==['71','87','103','119']
out=dict(build_refused=len(fails),closed_required=len(openings),restored_peak=max(after[i]['signed'] for i in changed))
for k,idx in [('restored',changed),('kept',kept),('all',sorted(changed+kept)),('variants',range(192,216))]:
    out[k]=aggregate([study[i] for i in idx])
for x in study[192:]:
    assert x['transpose']<1e-8 and x['reverse']<1e-8 and x['physical']<1e-8
    g=x['g']
    assert g[7]==-g[10] and g[8]==-g[11] and g[9]==g[12]==g[13]==0.
idx=sorted(changed+kept)
memory=rows('memory')
assert [x['i'] for x in memory]==idx
out['memory']={k:stats(x[k] for x in memory) for k in ['bind_peak','retained','cached','jac']}
if 'quick' not in sys.argv:
    runs=rows('costs')
    assert [x['i'] for x in runs]==idx
    seen={}
    for x in runs:
        a,b=x['ns']
        assert len(a)==len(b)==11
        seen[x['i']]=[[median(v) for v in zip(*trial)] for trial in (a,b)]
    for k,group in [('restored',changed),('kept',kept)]:
        vals=[seen[i] for i in group]
        cost=dict()
        for j,name in enumerate(['capture','first','cached','jac']):
            cost[name]=dict(candidate_us=stats(b[j]/1000 for a,b in vals))
            if k=='kept' or j==0:
                cost[name].update(parent_us=stats(a[j]/1000 for a,b in vals),ratio=median(b[j]/a[j] for a,b in vals))
        cost['jac_to_cached']=median(b[3]/b[2] for a,b in vals)
        out[k]['timing']=cost
print(json.dumps(out,indent=2,sort_keys=True,allow_nan=False))
negative=rows('refusal')
assert [r['case'] for r in negative]==['stock_turn','lost_capture','blind','above','retained']
for r in negative:
    for name in ['weighted','zero']:
        assert (isinstance(r[name],dict) and 'failure' in r[name])==(r['case']!='retained')
assert negative[0]['inertia']==negative[-1]['inertia']==negative[1]['inertia']
