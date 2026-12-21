"""Recompute the paired slot, short-face, placement and cylinder comparisons."""
from pathlib import Path
from statistics import median
import json,gzip
d=Path(__file__).parent
def read(name):
    p=d/(name+'.jsonl')
    with p.open() if p.exists() else gzip.open(str(p)+'.gz','rt') as f:return list(map(json.loads,f))
def step(r):return [r['direct'],r['48']['step'],r['128']['step']]
def peak(rows,key):
    return max((r[key],int(r['id'])) for r in rows if r[key]!=None)
def misses(rows,key):
    return [int(r['id']) for r in rows if r[key]>1e-8]
a,b=read('before'),read('after')
assert len(a)==len(b)==337
results=[]
for i,(x,y) in enumerate(zip(a,b)):
    assert x['id']==y['id']==str(i)
    if 'refused' in x:
        assert x==y
        continue
    for route in ('48','128'):
        assert {k:v for k,v in x[route].items() if k!='step'}=={k:v for k,v in y[route].items() if k!='step'}
    for q,r in zip(step(x),step(y)):
        assert q['valid'] and r['valid'] and r['shells']==r['solids']==1 and r['bounds']<1e-5 and r['volume']<1e-6
        assert q['faces']==r['faces'] and (q['properties']>1e-8 or r['properties']<=1e-8)
        assert q==x['direct'] and r==y['direct']
        results.append((q,r))
assert len(results)==438
summary=dict(attempts=len(a),built=len(results)//3,valid_imports=len(results),max_bounds=max(y['bounds'] for x,y in results),max_volume=max(y['volume'] for x,y in results))
for name,studies in [('old',a),('new',b)]:
    rows=read('stages-'+name)
    assert len(rows)==146
    for r in rows:
        r['peak']=max(r['errors'])
        assert r['peak']==studies[int(r['id'])]['direct']['properties']
    summary[name]=dict(vertices=sum(r['n'] for r in rows),rounded=sum(r['rounded'] for r in rows),
        misses=misses(rows,'peak'),components=[sum(r['errors'][i]>1e-8 for r in rows) for i in range(10)],
        worst={k:peak(rows,k) for k in ('max_abs','normalized','raw_to_read','native_to_read','cap','drift','center','radius','fit','tolerance','peak')},
        size=sum(r['size'] for r in rows),examples={r['id']:r['errors'] for r in rows if r['id'] in ['41','46','66','336']})
assert summary['new']['rounded']==0
summary['recovered']=sorted(set(summary['old']['misses'])-set(summary['new']['misses']))
rows=read('sections')
assert len(rows)==146
summary['cap_model']=dict(misses=misses(rows,'error'),symmetry=misses(rows,'sym'),worst={k:peak(rows,k) for k in ['error','sym','gap','rail','plane','quad']})
rows=read('diag')
assert [int(r['id']) for r in rows]==summary['old']['misses']
summary['diagnostics']={}
for key in ['baseline','shift','wall','shift_wall','local','axis','mapped','assembly']:
    ready=[r[key] for r in rows if 'properties' in r.get(key,{})]
    summary['diagnostics'][key]=dict(n=len(ready),passing=sum(s['valid'] and s['solids']==1 and s['properties']<=1e-8 for s in ready),worst=max(s['properties'] for s in ready))
for r in rows:
    if 'local_error' in r:
        assert r['id']=='46'
        continue
    assert r['axis']['placement']==[r['dx'],0.,0.]
    assert r['local']['values']==[x/r['scale']**p for x,p in zip(r['axis']['unplaced'],[3,4,4,4]+[5]*6)]
old_near,new_near=map(read,['neighbor-old','neighbor-new'])
assert len(old_near)==len(new_near)==48
for x,y in zip(old_near,new_near):
    if 'build_error' in x:assert x==y
    else:
        assert x['id']==y['id'] and x['same'] and y['same'] and y['valid'] and y['solids']==1
        assert y['bounds']<1e-5 and y['volume']<1e-6
for tag,data in [('old',old_near),('new',new_near)]:
    ready=[r for r in data if 'properties' in r]
    summary['neighbors_'+tag]=dict(n=len(data),built=len(ready),misses=misses(ready,'properties'),worst=peak(ready,'properties'))
assert summary['neighbors_old']['misses']==summary['neighbors_new']['misses']
assert read('signed-old')==read('signed-final')
for name in ('old','broad','final'):
    rows=read('signed-'+name)
    assert len(rows)==40 and all(r['valid'] and r['solids']==1 and r['same'] for r in rows)
    summary['tilted_'+name]=[i for i,r in enumerate(rows) if r['signed']<0]
old,new=map(read,('before-edges','after-edges'))
assert len(old)==len(new)==169
for x,y in zip(old,new):
    assert x['id']==y['id']
    if 'build_error' in x:
        assert x==y
        continue
    assert y['valid'] and y['solids']==y['shells']==1 and y['vertices']==4
    assert x['same'] and y['same'] and len(y['lengths'])==4
    assert y['chart']==(y['kind']=='EXTRUSION')
    assert y['area_error']<.01 and y['edge_error']<.01 and abs(y['angle']/y['sweep']-1)<.01 and y['tolerance']<=1e-7
def describe(rows):
    built=[r for r in rows if 'valid' in r]
    return dict(n=len(rows),built=len(built),changed_support=sum(r['chart'] for r in built),invalid=sum(not r['valid'] for r in built),valid_area_misses=sum(r['valid'] and r['area_error']>.01 for r in built),worst={k:max(r[k] for r in built) for k in ('area_error','edge_error','radius_error','tolerance')},worst_angle=max(abs(r['angle']/r['sweep']-1) for r in built),median_area_error=median(r['area_error'] for r in built))
for tag,rows in [('before',old),('after',new)]:
    summary[tag]=[describe(x) for x in (rows[:13],rows[13:121],rows[121:],rows)]
summary['cost']={}
for tag,src in [('before',old),('after',new)]:
    for i in [0,1]:
        rows=read(tag+str(i))
        assert len(rows)==13
        for a,b in zip(src,rows):
            assert a['hash']==b['sha256'] and a['id']==b['id'] and len(b['ns'])==31
        summary['cost'][tag+str(i)]=dict(median_us=median(median(r['ns'])/1000 for r in rows),median_bytes=median(r['size'] for r in rows))
print(json.dumps(summary,indent=2))
