"""Audit paired outcomes, keeping native failures and imperfect imports visible."""
from pathlib import Path
from statistics import median
import gzip,json
d=Path(__file__).parent
def read(name):
    p=d/(name+'.jsonl')
    with p.open() if p.exists() else gzip.open(str(p)+'.gz','rt') as f:return list(map(json.loads,f))
def step(r):return [r['direct'],r['48']['step'],r['128']['step']]
a,b=read('base'),read('after')
assert len(a)==len(b)==337
changed=[];misses=[];results=[]
for i,(x,y) in enumerate(zip(a,b)):
    assert x['id']==y['id']==str(i)
    if 'refused' in x:
        assert x==y
        continue
    if x!=y:changed.append(i)
    for route in ('48','128'):
        assert {k:v for k,v in x[route].items() if k!='step'}=={k:v for k,v in y[route].items() if k!='step'}
    for q,r in zip(step(x),step(y)):
        assert r['valid'] and r['shells']==r['solids']==1 and r['bounds']<1e-5 and r['volume']<1e-6
        assert q['faces']==r['faces'] and (q['properties']>1e-8)==(r['properties']>1e-8)
        if r['properties']>1e-8:misses.append(str(i))
        results.append((q,r))
summary=dict(attempts=len(a),built=len(results)//3,changed=changed,exchange=len(results),prior_invalid=sum(not x['valid'] for x,y in results),new_invalid=0,property_misses=len(misses),max_bounds=max(y['bounds'] for x,y in results),max_volume=max(y['volume'] for x,y in results))
assert len(results)==438 and len(misses)==81 and len(set(misses))==27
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
    if not y['chart']: assert y==x
    assert y['area_error']<.01 and y['edge_error']<.01 and abs(y['angle']/y['sweep']-1)<.01 and y['tolerance']<=1e-7
def describe(rows):
    built=[r for r in rows if 'valid' in r]
    return dict(n=len(rows),built=len(built),changed_support=sum(r['chart'] for r in built),invalid=sum(not r['valid'] for r in built),valid_area_misses=sum(r['valid'] and r['area_error']>.01 for r in built),worst={k:max(r[k] for r in built) for k in ('area_error','edge_error','radius_error','tolerance')},worst_angle=max(abs(r['angle']/r['sweep']-1) for r in built),median_area_error=median(r['area_error'] for r in built))
for tag,rows in [('before',old),('after',new)]:
    summary[tag]=[describe(x) for x in (rows[:13],rows[13:121],rows[121:],rows)]
props=read('analysis')
assert len(props)==27 and {x['id'] for x in props}==set(misses)
assert all(x['original']['worst']==8 for x in props)
summary['component_misses']=[sum(r['original']['errors'][i]>1e-8 for r in props) for i in range(10)]
for k in ['original','rescaled','shifted','local']:
    rows=[r[k] for r in props if 'max' in r[k]]
    summary[k]=dict(count=len(rows),passed=sum(r['max']<=1e-8 and r.get('valid',True) and r.get('solids',1)==1 for r in rows),worst=max(r['max'] for r in rows))
summary['cost']={}
for tag,src in [('before',old),('after',new)]:
    for i in [0,1]:
        rows=read(tag+str(i))
        assert len(rows)==13
        for a,b in zip(src,rows):
            assert a['hash']==b['sha256'] and a['id']==b['id'] and len(b['ns'])==31
        summary['cost'][tag+str(i)]=dict(median_us=median(median(r['ns'])/1000 for r in rows),median_bytes=median(r['size'] for r in rows))
print(json.dumps(summary,indent=2))
