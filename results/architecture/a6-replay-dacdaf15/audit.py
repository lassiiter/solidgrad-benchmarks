"""Check all edit outcomes and report diagnostics separately."""
import json
from pathlib import Path
from statistics import median
from collections import Counter
d=Path(__file__).parent

def rows(name):
    return list(map(json.loads,(d/(name+'.jsonl')).read_text().splitlines()))

def key(r):
    return r['id'],r['n'],r['gap']

def peaks(rs,keys):
    return {k:max(r[k] for r in rs) for k in keys.split()}

def checked(rs,keys):
    out=peaks(rs,keys)
    assert max(out.values())<=1e-8,out
    return out

out={}
old,new,trace,motion=map(rows,['baseline','results','trace','motion'])
ids=list(map(key,new))
assert len(set(ids))==len(ids)==96
assert all(ids==list(map(key,x)) for x in (old,trace,motion))
group=[]
outputs=['positions','normals']
for a,b,t,m in zip(old,new,trace,motion):
    assert a['layout']==b['layout']==t['same']==m['layout']
    assert (a['values'],a['jac'])==(b['values'],b['jac'])
    ok=t['trace'].get('ok',False)
    if 'distance' in t['trace']:
        assert t['trace']['distance']>1e-3 and t['trace']['recipe'].startswith('Boundary')
        assert t['recipe'] and t['rims']
    tag='retained' if ok else 'recovered' if t['same'] else 'mesh' if 'distance' in t['trace'] else 'topology'
    group.append(tag)
    for k in outputs:
        assert isinstance(a[k],dict)==ok
        assert isinstance(b[k],dict)==t['same']
        if ok:assert a[k]==b[k]
        if not t['same']:
            assert b[k].startswith('TopologyChangedError' if tag=='topology' else 'DiffError')
    assert ('failure' not in m['back'])==t['same']
assert Counter(group)==dict(retained=40,recovered=32,mesh=8,topology=16)
out['groups']=dict(Counter(group))
out['by_program_and_grid']={f'{i}/{n}':dict(Counter(g for r,g in zip(new,group) if (r['id'],r['n'])==(i,n))) for i,n in sorted(set(k[:2] for k in ids))}
out['forward']=checked([{k:r[k]['error'] for k in outputs} for r in new if r['layout']],'positions normals')
out['continuous']=checked(new,'values jac')
out['back']=checked([r['back'] for r in motion if r['layout']],'positions normals')
out['reset']=checked([r[k] for r in motion for k in ['again','reset']],'positions normals')
out['loads']=checked(motion,'roots adjoint add cancel zero shift_zero')
out['step']=checked([r['step'] for r in motion],'bounds mouth values')
probes=[p for r in motion for p in r['probes']]
assert len(probes)==384 and all(p['layout'] for p in probes)
for name,count in [('local',384),('wide',288),('fresh',384)]:
    vals=[p[name] for p in probes if name in p]
    assert len(vals)==count
    out[name]=dict(count=count,maxima=peaks(vals,'position normal combined'),position_above={str(t):sum(v['position']>t for v in vals) for t in [1e-5,1e-6]})
steps,ref=map(rows,['steps','midpoint'])
assert [key(r) for r,g in zip(new,group) if g=='topology']==list(map(key,steps))==list(map(key,ref))
columns=[c for r in steps for c in r['columns']]
assert len(columns)==64 and all(len(c)==6 for c in columns)
out['stencils']=[peaks(v,'h error'+(' five' if i else '')) for i,v in enumerate(zip(*columns))]
out['short_arc']=checked(ref,'position max_scaled')
poses,neighbors=map(rows,['poses','neighbors'])
assert len(poses)==len(neighbors)==64
for i,(r,t) in enumerate(zip(poses,neighbors)):
    assert t['id']=='neighbor-'+str(i) and t['same']==r['layout']
    for k in outputs:
        assert isinstance(r[k],float)==(t['same'] and not t['differences'])
        if isinstance(r[k],str):assert r[k].startswith('DiffError' if t['same'] else 'TopologyChangedError')
assert [i for i,t in enumerate(neighbors) if t['same'] and t['differences']]==[25]
assert sum(not t['same'] for t in neighbors)==8
for r in poses+motion:
    assert r['mesh']['paired'] and r['mesh']['min_area']>0 and r['mesh']['volume']>0
    assert r['stats']['local_probe_steps']==r['stats']['full_fallback_params']==0
    step=r if 'valid' in r else r['step']
    assert step['valid'] and step['solids']==1
out['other_poses']=checked(poses,'value rates step')|checked([r for r in poses if isinstance(r['positions'],float)],'positions normals')
for unit in ['time','heap']:
    out[unit]={}
    for version in ['before','after']:
        data=rows(version+'-'+unit)
        assert list(map(key,data))==ids
        assert all(r['ok']==(g=='retained' or (version=='after' and g=='recovered')) for r,g in zip(data,group))
        def value(x):
            if unit=='heap':return x
            assert len(x)==11
            return median(x)/1000
        out[unit][version]={g:{k:median(value(r[k]) for r,label in zip(data,group) if label==g) for k in ['capture','positions','normals','fresh','cached']} for g in sorted(set(group))}
print(json.dumps(out,indent=2,allow_nan=False))
