"""Reduce station, mass-property and support measurements without a kernel build."""
from pathlib import Path
from statistics import median
from collections import Counter
import json,gzip,math
d=Path(__file__).parent
def read(key):
    f=d/(key+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:return list(map(json.loads,stream))
def missed(a):return [int(x['id']) for x in a if x['direct']['properties']>1e-8]
def describe(a):return dict(n=len(a),miss=sum(x>1e-8 for x in a),median=median(a),peak=max(a))
def compare(a,b):
    assert len(a)==len(b)
    return dict(old=describe(a),new=describe(b),improved=sum(x>y for x,y in zip(a,b)),worse=sum(x<y for x,y in zip(a,b)),lost=sum(x<=1e-8<y for x,y in zip(a,b)),gained=sum(y<=1e-8<x for x,y in zip(a,b)))
a,b=map(read,('before','after'))
assert len(a)==len(b)==337
out={}
old=[];new=[]
for i,(x,y) in enumerate(zip(a,b)):
    assert x['id']==y['id']==str(i)
    if 'refused' in x:
        assert x==y
        continue
    for route in ['48','128']:
        assert {k:v for k,v in x[route].items() if k!='step'}=={k:v for k,v in y[route].items() if k!='step'}
        assert x[route]['step']==x['direct'] and y[route]['step']==y['direct']
    for r in [x['direct'],y['direct']]:
        assert r['valid'] and r['solids']==r['shells']==1 and r['volume']<1e-6 and r['bounds']<1e-5
    old.append(x)
    new.append(y)
assert len(old)==146 and missed(old)==missed(new)
out['retained']=dict(attempts=len(a),built=len(old),valid_imports=len(old)*3,misses=missed(old),max_volume=max(r['direct']['volume'] for r in new),max_bounds=max(r['direct']['bounds'] for r in new))
out['changes']=[(int(x['id']),x['direct']['properties'],y['direct']['properties']) for x,y in zip(old,new) if x!=y]
out['primary']=compare(*[[r['direct']['properties'] for r in rows if int(r['id']) in missed(old)] for rows in [old,new]])
changes=[r[0] for r in out['changes']]
quick=[read('quick-'+k) for k in ['old','new']]
assert [int(x['id']) for x,y in zip(*quick,strict=True) if x['sha']!=y['sha']]==changes
for tag,src,raw in zip(['old','new'],(old,new),quick,strict=True):
    for x,y in zip(src,raw,strict=True):
        assert y['id']==x['id']
        if 'check' in y:assert x['direct']['properties']==y['check']['peak']
    out[tag+'_components']=[sum(r['check']['errors'][i]>1e-8 for r in raw if 'check' in r) for i in range(10)]
    supports=read('supports-'+tag)
    assert [int(r['id']) for r in supports]==changes
    rims=[v for r in supports for v in r['rims']]
    assert all(len(r['rims'])==len(next(x['rims'] for x in raw if x['id']==r['id']))>0 for r in supports)
    out[tag+'_rims']=dict(n=len(rims),off=sum(v['dc']>0 or v['dr']>0 for v in rims),radius=max(v['dr'] for v in rims),center=max(v['dc'] for v in rims))
assert out['new_rims']['off']==0
s=read('stations')
assert len(s)==337
for place in ['after','before']:
    group=[x for x in s if x['place']==place]
    out[place+'_builds']=dict(Counter(('local' if 'local' in x else 'failed')+'_'+('world' if 'world' in x else 'failed') for x in group))
placed=[x for x in s if 'vertices' in x]
assert len(placed)==78
for k in ('uses','vertices','supports'):
    out[k]=dict(n=sum(x[k]['total'] for x in placed),changed=sum(x[k]['changed'] for x in placed),max=max(x[k]['peak'] for x in placed))
for loc in ['local','world']:
    out[loc+'_caps']={k:describe([r[loc][k] for r in placed]) for k in ['error','sym','gap','plane','rail','quad']}
    out[loc+'_asymmetric']=[r['id'] for r in placed if r[loc]['sym']>1e-8]
frames=[r for r in read('frames') if 'local' in r]
assert [int(r['id']) for r in frames]==missed(old)
out['placement']={k:describe([x[k]['peak'] for x in frames]) for k in ['local','world','copy','centered','undo_text','move_text','placed','unplaced','move_location']}
out['epsilon']={k:describe([r['epsilon'][k]['peak'] for r in frames]) for k in frames[0]['epsilon']}
for name in ['candidates','chart']:
    data=read(name)
    assert [int(r['id']) for r in data]==missed(old)
    out[name]={k:describe([r[k]['peak'] for r in data]) for k in data[0] if k!='id'}
for tag in ['sample','rotation']:
    vals=[]
    for name in ['old','new']:
        rr=read(tag+'-'+name)
        assert len(rr)==(160 if tag=='sample' else 80)
        assert all(r['valid'] and r['solids']==1 and r.get('same',True) for r in rr)
        vals.append([r.get('check',r)['peak'] for r in rr])
    out[tag]=compare(*vals)
x,y=map(read,('neighbor-new','neighbor'))
assert len(x)==len(y)==48
for u,v in zip(x,y):
    if 'build_error' in u:assert u==v
    else:assert v['valid'] and v['same'] and v['solids']==1 and v['volume']<1e-6 and v['bounds']<1e-5
out['neighbors']=compare(*[[r['properties'] for r in data if 'properties' in r] for data in [x,y]])
abl=read('ablate')
assert len(abl)==36
out['cap_substitution']={k:describe([max(map(abs,row[k]['difference'])) for row in abl]) for k in ('old','low','high','both')}
out['cost']={}
for tag,src in zip(['before','after'],quick,strict=True):
    for i in range(6):
        vals=read(tag+str(i))
        assert [int(x['id']) for x in vals]==changes
        for x in vals:
            rec=next(v for v in src if v['id']==x['id'])
            assert len(x['ns'])==31 and rec['sha']==x['sha256'] and rec['size']==x['size']
        out['cost'][tag+str(i)]=dict(median_us=median(median(x['ns']) for x in vals)/1000,median_bytes=median(x['size'] for x in vals),sha=vals[0]['extension'])
print(json.dumps(out,indent=2,allow_nan=False))
