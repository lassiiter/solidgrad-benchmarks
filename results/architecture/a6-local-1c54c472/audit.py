"""Reduce placement, mass-property and support measurements without a kernel build."""
from pathlib import Path
from statistics import median
import json,gzip,math
d=Path(__file__).parent
def read(key):
    f=d/(key+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:return list(map(json.loads,stream))
def missed(a):return [int(x['id']) for x in a if x['direct']['properties']>1e-8]
def describe(a):return dict(n=len(a),miss=sum(x>1e-8 for x in a),median=median(a),peak=max(a))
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
assert a==b
def errors(data):
    return {**describe([r['peak'] for r in data]),'miss_by_term':[sum(r['errors'][i]>1e-8 for r in data) for i in range(10)]}
P=read('placements')
C=read('caps')
A=read('old');B=read('new')
assert len(P)==len(C)==78 and len(A)==len(B)==390
I=[[float(i==j) for j in range(4)] for i in range(4)]
fields=('world','local','axis','mapped','assembly')
for j,(p,c) in enumerate(zip(P,C)):
    assert c['id']==p['id']
    assert p['world']['phys']['peak']==a[int(p['id'])]['direct']['properties']
    prev,now=[dict(zip(fields,src[5*j:5*j+5])) for src in (A,B)]
    assert now['mapped']==prev['mapped'] and now['mapped']['report_error']=='No solids found in STEP file'
    assert prev['world']==now['world'] and prev['local']==now['local']
    T=[r.copy() for r in I];T[0][3]=p['x']
    for key in fields:
        v=now[key];u=prev[key]
        assert u['mode']==v['mode']==key and u['id']==v['id']==p['id']
        if key=='mapped':continue
        assert v['skipped']==u['skipped']==0 and v['solids']==u['solids'] and len(v['solids'])==1
        body=v['solids'][0]['body']
        assert u['poses']==[[body,T if key=='assembly' else I]]
        assert u['flat']=={'Ok':1}
        expected=T if key in ('assembly','axis') else I
        assert v['poses']==[[body,expected]]
        if expected!=I:assert 'ReadResult.occurrences' in v['flat']['Err']
        else:assert v['flat']=={'Ok':1}
        if key in ('assembly','axis'):assert v['solids']==now['local']['solids']
    for key in ('world','axis','mapped','assembly'):
        v=p[key]
        assert v['world']['valid'] and v['phys']['valid'] and v['world']['solids']==v['world']['shells']==1
        if key!='world':
            assert v['same'] and v['inverse_partner'] and not v['partner']
            assert v['leaf']==v['unpacked']==p['local']==c['rebuilt']
            assert v['location'][0]==[p['x'],0.,0.] and v['copy_pose']==v['location']
            assert {k:w for k,w in v.items() if k!='sha'}=={k:w for k,w in p['axis'].items() if k!='sha'}
    assert c['local']==c['inverse']
    assert all(z['different']==0 for z in p['compound_geometry'].values())
out['reader']=dict(programs=len(P),nonzero=sum(r['x']!=0 for r in P),unchanged_original=sum(x==y for x,y in zip(A,B) if x['mode'] in ('world','local')),unsupported_mapped=len(P))
def route(k):return [p[k[0]][k[1]] if len(k)==2 else p[k[0]] for p in P]
out['measurement']={}
for k in [('world','world'),('world','phys'),('local',),('copy',),('axis','world'),('axis','phys'),('axis','compound'),('axis','leaf')]:
    z=route(k)
    out['measurement']['_'.join(k)]=dict(**errors(z),miss_ids=[int(p['id']) for p,r in zip(P,z) if r['peak']>1e-8])
out['caps']={}
for k in ['local','world','placed','back','inverse']:
    out['caps'][k]=dict(**describe([c[k]['peak'] for c in C]),max_gap=max(c[k]['gap'] for c in C),max_quad=max(c[k]['quad'] for c in C),max_disagreement=max(c[k]['disagreement'] for c in C),miss_ids=[int(c['id']) for c in C if c[k]['peak']>1e-8])
out['changes']={}
for k in ['forward','back','placed','moved','underlying','compound_geometry','world_geometry','inverse_geometry']:
    out['changes'][k]={}
    for field in sorted(set().union(*(p[k].keys() for p in P))):
        group=[p[k][field] for p in P if field in p[k]]
        out['changes'][k][field]=dict(files=len(group),peak=max(z['peak'] for z in group),**{key:sum(z[key] for z in group) for key in ['n','different','beyond']})
r=read('oriented');u=read('oriented-read');physical=read('rotation-new')
assert len(r)==len(physical)==80 and len(u)==160
out['rotations']={}
for i,k in enumerate(('axis','assembly')):
    diff=[]
    for x,y,z in zip(r,u[i::2],physical,strict=True):
        assert x['angles']==z['angles'] and x['id']==y['id']==z['id'] and k==y['mode']
        assert y['skipped']==0 and len(y['poses'])==len(y['solids'])==1 and 'Err' in y['flat']
        assert x[k]['valid'] and x[k]['shells']==1 and x[k]['same'] and x[k]['leaf']['peak']<=1e-8
        expected=[a+[x['x'] if j==0 else 0.] for j,a in enumerate(x['rotation'])]
        for mat in [x[k]['matrix'],y['poses'][0][1]]:
            diff.append(max(abs(expected[j][m]-mat[j][m]) for j in range(3) for m in range(4)))
    assert max(diff)<2e-15
    out['rotations'][k]=dict(transform_error=max(diff),leaf=errors([v[k]['leaf'] for v in r]),physical=errors([v[k]['phys'] for v in r]),**{stage:{term:max(v[k][stage][term] for v in r if term in v[k][stage]) for term in sorted(set().union(*(x[k][stage] for x in r)))} for stage in ['world','after_copy']})
samples=read('sample-new');rims=[v for r in read('supports-new') for v in r['rims']]
assert len(samples)==160 and len(rims)==76 and all(v['dr']==v['dc']==0 for v in rims)
assert all(x['valid'] and x['solids']==1 and x.get('same',True) for x in samples+physical)
out['offsets']=errors(samples);out['rotated_original']=errors([x['check'] for x in physical])
neigh=read('neighbor')
assert len(neigh)==48
for v in neigh:
    if 'build_error' not in v:assert v['valid'] and v['same'] and v['solids']==1 and v['volume']<1e-6 and v['bounds']<1e-5
out['neighbors']=describe([v['properties'] for v in neigh if 'properties' in v])
out['cost']={}
ids=[r['id'] for r in read('supports-new')]
for i in range(6):
    baseline=read('before'+str(i))
    for tag in ['before','after']:
        vals=read(tag+str(i))
        assert [r['id'] for r in vals]==ids and len(ids)==22
        for x,y in zip(vals,baseline,strict=True):
            assert x['sha256']==y['sha256'] and x['size']==y['size'] and len(x['ns'])==31
        out['cost'][tag+str(i)]=dict(median_us=median(median(x['ns']) for x in vals)/1000,median_bytes=median(x['size'] for x in vals),sha=vals[0]['extension'])
print(json.dumps(out,indent=2,allow_nan=False))
