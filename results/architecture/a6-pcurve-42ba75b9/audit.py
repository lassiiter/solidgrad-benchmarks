"""Replay the controlled trim substitutions without building a kernel."""
from pathlib import Path
from statistics import median
from collections import Counter
import gzip,json,math
d=Path(__file__).parent
b=d.parent if (d.parent/'a6-cap-frames-e76135fb').exists() else Path('../solidgrad-benchmarks/results/architecture')
last=b/'a6-cap-frames-e76135fb'
def read(k,p=d):
    a=p/(k+'.jsonl')
    with a.open() if a.exists() else gzip.open(str(a)+'.gz','rt') as f:return list(map(json.loads,f))
def peak(a):return max(map(abs,a))
def stats(a):
    a=list(a)
    return dict(n=len(a),peak=max(a),miss=sum(x>1e-8 for x in a))
def compare(a):
    a=list(a)
    return dict(before=stats(x for x,y in a),after=stats(y for x,y in a),lost=sum(x<=1e-8<y for x,y in a),gain=sum(y<=1e-8<x for x,y in a),worse=sum(x<y for x,y in a),better=sum(x>y for x,y in a))
def report(v):
    return dict(**stats(map(peak,v)),terms=[sum(abs(x)>1e-8 for x in col) for col in zip(*v,strict=True)])
out={}
r=read('test')
c=read('closest')
probes=read('probe')
assert len(c)==len(r)==len(probes)==78
assert [x['id'] for x in c]==[x['id'] for x in r]==[x['id'] for x in probes]
base=read('after',last)
miss=[x['id'] for x in base if x.get('direct',{}).get('properties',0)>1e-8]
assert len(miss)==15
out['miss']=miss
modes=list(r[0])[1:]
out['modes']={}
for m in modes:
    v=[x[m] for x in r]
    invalid=[x['id'] for x in r if not x[m]['valid'] or not x[m]['world']]
    assert all(x[m]['shells']==x[m]['solids']==1 and all(x[m][k]==x['base'][k] for k in ('faces','edges')) for x in r)
    fail=[x['id'] for x in r if x[m]['peak']>1e-8]
    if m!='constant':assert fail==miss and not invalid
    out['modes'][m]=dict(invalid=invalid,fail=fail,pc=sum(x['pc'] for x in v),changed=sum(x[m]['errors']!=x['base']['errors'] for x in r),**report([x['errors'] for x in v]))
for x,z,f in zip(r,c,read('flux-new',last),strict=True):
    assert x['id']==f['id'] and x['base']['sha']==f['sha']
    assert not z['changed'] and z['base']['flux']==f['world']
    for m in ['base','wall']:
        assert x[m]['sha']==z[m]['sha'] and x[m]['errors']==z[m]['inverse']['errors']
        assert x[m]['valid'] and z[m]['direct']['valid']
        for loop,face in zip(z[m]['inspection']['loops'],z[m]['flux']['faces'],strict=True):assert loop['kind']==face['kind']
    def senses(v):
        return [(e['edge'],e['curve'],e['kind'],[(t['orientation'],t['face']) for t in e['uses']]) for e in v['inspection']['edges']]
    assert senses(z['base'])==senses(z['wall'])
assert len(read('read'))==len(modes)*78
for j,x in enumerate(read('read')):
    assert x['id']==r[j//len(modes)]['id'] and x.pop('mode')==modes[j%len(modes)]
    if j%len(modes)==0:ref=x
    assert x==ref and x['skipped']==0 and x['flat']==dict(Ok=1)
out['solidgrad_reads']=len(modes)*78
def study(c):
    edges=[e for x in c for e in x['inspection']['edges']]
    uses=[z for e in edges for z in e['uses']]
    loops=[f for x in c for f in x['inspection']['loops']]
    def gaps(edges):
        return dict(ends=max(peak(e['ends']) for e in edges),inside=max(e['inside'] for e in edges),closest=max(max(e['ab'],e['ba']) for e in edges),closest_interior=max(e['inner'] for e in edges))
    return dict(edges=len(edges),uses=len(uses),faces=len(loops),types=Counter(u['pc'] for u in uses),seams=gaps(edges),curves=gaps(uses),
        writer_vertex=max(peak(e['writer']) for e in edges),imported_vertex=max(peak(e['inverse']) for e in edges),
        end_change=max(peak(e['change']) for e in edges),lifted_vertex=max(peak(u['vertex']) for u in uses),within=max(max(f['gap'].values()) for f in loops),
        closure=max(peak(x['flux']['closure']) for x in c),joined_closure=max(peak(x['joined']['closure']) for x in c),
        sensitivity=max(x['joined']['sensitivity'] for x in c),joined_sensitivity=max(x['joined']['joined_sensitivity'] for x in c),
        direct=report([x['direct']['errors'] for x in c]),inverse=report([x['inverse']['errors'] for x in c]),
        independent=report([x['flux']['flux'] for x in c]),joined=report([x['joined']['after'] for x in c]))
for m in ['base','wall']:
    out[m]=study([x[m] for x in c])
    assert [x['id'] for x in c if peak(x[m]['joined']['after'])>1e-8]==miss
p=[x for x in probes if 'plane0' in x]
assert len(p)==9 and all(x[m+str(k)]['valid'] for x in p for m in ('plane','rim','rail') for k in [0,1])
out['perturbations']={m:sum(x[m+'0']['uses']!=x[m+'1']['uses'] for x in p) for m in ('plane','rim','rail')}
out['max_rail']=max((e['lateral'],x['id'],e['edge']) for x in probes for e in x['rails'])
out['max_midpoint']=max((e['midpoint'],x['id'],e['edge']) for x in probes for e in x['chords'])
out['reverse_circles_omitted']=sum(q<0 for x in probes for q in x['circles'])
for key in ['rounding','partial']:
    a=read(key)
    assert [x['id'] for x in a]==[x['id'] for x in r]
    out[key]={}
    for k in a[0]:
        if k in ['id','groups']:continue
        v=[x[k] if key=='rounding' else x[k]['phys'] for x in a]
        assert all(z['valid'] and z['solids']==1 for z in v)
        out[key][k]=report([z['errors'] for z in v])
arcs={x['id']:x for x in read('arcs')}
assert len(arcs)==16 and all(x['check']['world'] and x['check']['valid'] and x['check']['solids']==x['check']['shells']==1 for x in arcs.values())
assert all(x['id'] in arcs or not x['chords'] for x in probes)
out['arcs']=study([arcs[x['id']]['result'] if x['id'] in arcs else x['base'] for x in c])
out['arc_delta']=compare((x['base']['inverse']['peak'],arcs[x['id']]['check']['peak']) for x in c if x['id'] in arcs)
native={x['id']:x for x in read('read') if x['mode']=='base'}
extra=[]
assert len(read('arc-read'))==16
for x in read('arc-read'):
    y=native[x['id']]
    assert x['poses']==y['poses'] and x['flat']==y['flat'] and x['skipped']==0
    a,=y['solids']
    z,=x['solids']
    assert z['faces']==a['faces'] and z['edges']==a['edges']+16
    assert all(p in z['points'] for p in a['points'])
    q=[p for p in z['points'] if p not in a['points']]
    assert len(q)==16
    extra.extend(min(math.dist(p,u) for u in a['points']) for p in q)
out['reader_added']=dict(n=len(extra),nearest_mm=max(extra))
for m in ['base','wall']:
    out[m]['quadrature']=max(abs(z-t) for x in c for z,t in zip(x[m]['flux']['flux'],x[m]['flux']['half']))
    assert out[m]['quadrature']<1e-10
out['replaced']=sum(len(x['log']) for x in arcs.values())
v=read('arc_sign')
assert len(v)==64 and all(x['candidate']['valid'] and x['candidate']['world'] and x['candidate']['solids']==x['candidate']['shells']==1 for x in v)
out['arc_signed']=compare((x['base']['peak'],x['candidate']['peak']) for x in v)
for k,src in [('axes','axes-new'),('neighborhood','neighbor')]:
    def err(x):return x['check']['peak'] if k=='axes' else x['properties']
    pairs=[]
    for x,y in zip(read(src,last),read('arc-'+k),strict=True):
        assert x['id']==y['id']
        if 'build_error' in x:
            assert x==y
            continue
        assert y['valid'] and y['solids']==1 and y.get('shells',1)==1
        if y['count']:pairs.append((err(x),err(y)))
        else:assert err(x)==err(y)
    out['arc_'+k]=compare(pairs)
assert not any(v['lost'] for k,v in out.items() if k.startswith('arc_'))
pairs=read('paired-export')
sec=read('second')
assert len(pairs)==132 and len(sec)==264
old,new=pairs[0]['extensions']
assert all(p['extensions']==[old,new] for p in pairs)
assert all(z['sha256']==next(x['sha'][[old,new].index(z['extension'])] for x in pairs if x['id']==z['id']) for z in sec)
out['timing']=dict(separate_ns=[median(median(x['ns']) for x in sec if x['extension']==k) for k in (old,new)],paired_ratio=median(median(x['ns'][1])/median(x['ns'][0]) for x in pairs))
print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
