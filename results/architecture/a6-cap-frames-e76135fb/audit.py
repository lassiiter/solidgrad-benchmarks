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
def prior(k):
    p=d.parent/'a6-local-1c54c472'
    if not p.exists():p=Path('../solidgrad-benchmarks/results/architecture/a6-local-1c54c472')
    with gzip.open(p/(k+'.jsonl.gz'),'rt') as f:return list(map(json.loads,f))
assert a==prior('after') and len(old)==len(new)==146
assert set(missed(new)) < set(missed(old))
out['retained']=dict(attempts=len(a),built=len(new),valid_imports=len(new)*3,old_miss=missed(old),new_miss=missed(new),max_volume=max(r['direct']['volume'] for r in new),max_bounds=max(r['direct']['bounds'] for r in new))
def peak(a):return max(map(abs,a))
def failures(x):return [sum(abs(v[i])>1e-8 for v in x) for i in range(10)]
def change(data):
    a,b=zip(*data)
    return dict(old=describe(a),new=describe(b),improved=sum(x>y for x,y in data),worse=sum(x<y for x,y in data),lost=sum(x<=1e-8<y for x,y in data),gained=sum(y<=1e-8<x for x,y in data))
def comparison(rows):
    x,y=zip(*rows)
    stats=change([(peak(u),peak(v)) for u,v in rows])
    assert not stats['lost']
    return dict(**stats,old_terms=failures(x),new_terms=failures(y),
        gains=[sum(abs(u[i])>1e-8>=abs(v[i]) for u,v in rows) for i in range(10)],
        losses=[sum(abs(u[i])<=1e-8<abs(v[i]) for u,v in rows) for i in range(10)])
before,after=read('flux'),read('flux-new')
assert len(before)==len(after)==78
X,Y=read('diff-old'),read('diff-new')
assert len(X)==len(Y)==len(old)
changed=[]
for x,y,r in zip(X,Y,old,strict=True):
    assert x['id']==y['id']==r['id'] and x['other']==y['other']
    if x==y:continue
    assert x['frames'].keys()==y['frames'].keys()
    delta=[k for k,u in x['frames'].items() if u!=y['frames'][k]]
    assert len(delta)==1 and x['frames'][delta[0]][0]==y['frames'][delta[0]][0]
    changed.append(int(x['id']))
assert changed==[int(x['id']) for x,y in zip(a,b) if x!=y]
out['changed_one_direction']=changed
for j,(x,y) in enumerate(zip(before,after)):
    assert x['id']==y['id'] and x['local']==y['local']
    for z,report,raw in [(x,a,X),(y,b,Y)]:
        assert z['valid'] and z['step_pcurves']==0
        assert z['sha']==next(v['file'] for v in raw if v['id']==z['id'])
        q=z['world']
        assert abs(peak(q['gprop'])-report[int(z['id'])]['direct']['properties'])<1e-18
        for e in q['seams']:
            u,v=e['uses']
            assert u['face']!=v['face'] and u['orientation']==-v['orientation']
        assert len(x['world']['seams'])==len(y['world']['seams'])
def signed(r):
    def cap(f):return f['kind']=='PLANE' and abs(f['terms'][2])>max(abs(f['terms'][0]),abs(f['terms'][1]))
    def contribution(tag):return [sum(f['terms'][k] for f in r['faces'] if cap(f)==tag) for k in (9,11)]
    return dict(caps=contribution(True),walls=contribution(False))
def flux_stats(group,tag):
    rows=[x[tag] for x in group]
    seams=[e for x in rows for e in x['seams']]
    uses=[u for e in seams for u in e['uses']]
    quad=max(abs(x-y) for z in rows for x,y in zip(z['flux'],z['half']))
    assert quad<1e-10
    return dict(files=len(rows),faces=sum(len(r['faces']) for r in rows),edges=len(seams),uses=len(uses),quad=quad,
        pcurves={k:sum(u['pc']==k for u in uses) for k in sorted(set(u['pc'] for u in uses))},
        **{k:describe([peak(z[k]) for z in rows]) for k in ['flux','base','origin','closure','gprop']},
        **{t+'_'+f:max(y[f] for y in src) for t,src in [('pair',seams),('edge',uses)] for f in ('ends','inside')},
        missed_ids=[int(x['id']) for x in group if peak(x[tag]['flux'])>1e-8])
out['flux']={key:flux_stats(g,tag) for key,g,tag in [('old',before,'world'),('new',after,'world'),('local',after,'local')]}
out['components']=comparison([(x['world']['gprop'],y['world']['gprop']) for x,y in zip(before,after)])
out['primary']={x['id']:dict(old=x['world']['gprop'],new=y['world']['gprop'],old_signed=signed(x['world']),new_signed=signed(y['world'])) for x,y in zip(before,after) if int(x['id']) in changed}
for name,trial,control in [('rotation',read('rotation-new'),prior('rotation-new')),('sample',read('sample-new'),prior('sample-new')),('axes',read('axes-new'),read('axes-old')),('projection',read('projected'),prior('rotation-new'))]:
    assert len(trial)==len(control)==(160 if name=='sample' else 80)
    if name=='rotation':assert trial==control
    cases=[]
    for x,y in zip(control,trial):
        for k in ('id','angles','shift','scale','target','factor'):assert x.get(k)==y.get(k)
        for z in [x,y]:
            assert z['valid'] and z['solids']==z.get('shells',1)==1 and z.get('same',True)
        cases.append((x.get('check',x)['errors'],y.get('check',y)['errors']))
    out[name]=comparison(cases)
n0,n1=prior('neighbor'),read('neighbor')
assert len(n0)==len(n1)==48
for x,y in zip(n0,n1):
    if 'build_error' in x:assert x==y
    else:assert y['valid'] and y['same'] and y['solids']==1 and y['volume']<1e-6 and y['bounds']<1e-5
out['neighbors']=change([(x['properties'],y['properties'])for x,y in zip(n0,n1) if 'properties' in x])
assert not out['neighbors']['lost']
rims=[v for x in read('supports-new') for v in x['rims']]
assert len(rims)==76 and all(z['dr']==z['dc']==0 for z in rims)
P=read('placements')
C=read('caps')
assert len(P)==len(C)==78
for x,y,p,q in zip(prior('placements'),P,prior('caps'),C,strict=True):
    for k in ('id','local','axis','assembly','mapped','compound_geometry','back','forward','copy'):assert x[k]==y[k]
    assert y['world']['world']['valid'] and y['world']['phys']['peak']==b[int(y['id'])]['direct']['properties']
    assert p==q
out['world_direct']=change([(x['world']['world']['peak'],y['world']['world']['peak']) for x,y in zip(prior('placements'),P)])
out['caps']=describe([c['world']['peak']for c in C])
out['charts']={key:describe([z[key]['peak'] for z in read('align')]) for key in read('align')[0] if key!='id'}
out['cost']={}
ids=[r['id'] for r in read('supports-new')]
for i in range(6):
    baseline=read('before'+str(i))
    for tag in ['before','after']:
        vals=read(tag+str(i))
        assert [r['id'] for r in vals]==ids and len(ids)==22
        for x,y in zip(vals,baseline,strict=True):
            assert x['sha256']==next(r['file'] for r in (X if tag=='before' else Y) if r['id']==x['id']) and len(x['ns'])==31
        out['cost'][tag+str(i)]=dict(median_us=median(median(x['ns']) for x in vals)/1000,median_bytes=median(x['size'] for x in vals),sha=vals[0]['extension'])
linked=read('links_uv')
assert len(linked)==78
for z,y in zip(linked,after):
    assert z['id']==y['id'] and z['before']==y['world']['flux'] and z['joined_sensitivity']<1e-10
assert [int(z['id']) for z in linked if peak(z['after'])>1e-8]==missed(new)
out['joined']=dict(miss=describe([peak(z['after']) for z in linked]),gap=max(f['gap'] for x in linked for f in x['faces']),sensitivity=max(z['sensitivity'] for z in linked),joined_sensitivity=max(z['joined_sensitivity'] for z in linked),closure=max(peak(z['closure'])for z in linked))
paired=read('paired-export')
assert len(paired)==132
for z in paired:
    assert z['extensions']==[out['cost'][k+'0']['sha'] for k in ('before','after')]
    assert z['sha']==[next(x['file'] for x in r if x['id']==z['id'])for r in (X,Y)]
    assert all(len(ns)==31 for ns in z['ns'])
out['paired_us']=[[median(median(x['ns'][k]) for x in paired if x['trial']==i)/1000 for i in range(6)]for k in range(2)]
out['paired_ratio']=median([median(x['ns'][1])/median(x['ns'][0]) for x in paired])
second=read('second')
assert len(second)==12*22
out['second_us']={'before':[],'after':[]}
for i,tag in enumerate(['before','after','after','before','after','before','before','after','before','after','after','before']):
    batch=second[22*i:22*(i+1)]
    assert [x['id'] for x in batch]==ids
    for x in batch:
        assert x['extension']==out['cost'][tag+'0']['sha'] and len(x['ns'])==31
        assert x['sha256']==next(v['file'] for v in (X if tag=='before' else Y) if v['id']==x['id'])
    out['second_us'][tag].append(median(median(x['ns']) for x in batch)/1000)
print(json.dumps(out,indent=2,allow_nan=False))
