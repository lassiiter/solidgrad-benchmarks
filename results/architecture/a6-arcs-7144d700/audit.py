"""Offline comparison of production STEP files and the two readers."""
from pathlib import Path
from statistics import median
from collections import Counter
import math,json,gzip
d=Path(__file__).parent
b=d.parent if (d.parent/'a6-cap-frames-e76135fb').exists() else Path('../solidgrad-benchmarks/results/architecture')
last=b/'a6-cap-frames-e76135fb'
j=b/'a6-local-1c54c472'
u=b/'a6-pcurve-42ba75b9'
def rows(k,p=d):
    f=p/(k+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:return list(map(json.loads,stream))
def peak(x):return max(map(abs,x))
def stats(v):
    v=list(v)
    return dict(n=len(v),miss=sum(x>1e-8 for x in v),peak=max(v),median=median(v))
def paired(x):
    x=list(x)
    return dict(before=stats(a for a,b in x),after=stats(b for a,b in x),better=sum(b<a for a,b in x),worse=sum(b>a for a,b in x),lost=sum(a<=1e-8<b for a,b in x),gain=sum(b<=1e-8<a for a,b in x))
def terms(v):return dict(**stats(map(peak,v)),term_misses=[sum(abs(x)>1e-8 for x in h) for h in zip(*v,strict=True)])
out={}
old,new=rows('after',last),rows('after')
native=rows('programs-surfaces')
assert len(old)==len(new)==len(native)==337
built=[]
for i,(a,z,s) in enumerate(zip(old,new,native)):
    assert a['id']==z['id']==s['id']==str(i)
    if 'refused' in a:
        assert z==a and 'failure' in s
        continue
    built.append(i)
    assert 'planes' in s
    for key in ['48','128']:
        assert {k:v for k,v in a[key].items() if k!='step'}=={k:v for k,v in z[key].items() if k!='step'}
        assert z[key]['step']==z['direct']
    assert z['direct']['valid'] and z['direct']['solids']==z['direct']['shells']==1
    assert z['direct']['bounds']<1e-5 and z['direct']['volume']<1e-6
assert len(built)==146
out['primary']=paired((old[i]['direct']['properties'],new[i]['direct']['properties']) for i in built)
out['primary'].update(valid_imports=3*len(built),fail_build=337-len(built),max_volume=max(new[i]['direct']['volume'] for i in built),max_bounds=max(new[i]['direct']['bounds'] for i in built))
for name,base in [('axes-new',last),('sample-new',last),('rotation-new',j),('neighbor',last)]:
    v=[]
    for a,z in zip(rows(name,base),rows(name),strict=True):
        assert a['id']==z['id']
        if 'build_error' in a:
            assert z==a
            continue
        for k in ['angle','angles','scale','factor','shift','target','x','turn','place']:
            assert a.get(k)==z.get(k)
        assert z['valid'] and z['solids']==z.get('shells',1)==1 and z.get('same',True)
        def value(r):return r['properties'] if name=='neighbor' else r.get('check',r)['peak']
        v.append((value(a),value(z)))
    out[name]=paired(v)
    assert not out[name]['lost']
shapes=rows('old-shape'),rows('new-shape')
readers=rows('old-read'),rows('new-read')
changed=[]
rims=[]
for i,a,z,x,y in zip(built,*shapes,*readers,strict=True):
    assert str(i)==a['id']==z['id']==x['id']==y['id']
    assert x['flat']==y['flat']==dict(Ok=1) and x['skipped']==y['skipped']==0
    assert [m for k,m in x['poses']]==[m for k,m in y['poses']]
    assert a['inv']['peak']==old[i]['direct']['properties'] and z['inv']['peak']==new[i]['direct']['properties']
    if a['sha']==z['sha']:
        assert x==y and a==z
        continue
    changed.append(i)
    before,=x['solids'];after,=y['solids']
    assert before['faces']==after['faces'] and before['edges']+16==after['edges']
    extra=set(map(tuple,after['points']))-set(map(tuple,before['points']))
    assert len(extra)==16 and set(map(tuple,before['points'])).issubset(set(map(tuple,after['points'])))
    assert native[i]['split'] and not native[i]['clip']
    turns=[]
    for e,f in zip(a['edges'],z['edges'],strict=True):
        assert e['ends']==f['ends']
        assert [s[1:] for s in e['faces']]==[s[1:] for s in f['faces']]
        if e['kind']==f['kind']:
            assert {k:v for k,v in e.items() if k not in ('id','faces')}=={k:v for k,v in f.items() if k not in ('id','faces')}
            continue
        assert e['kind']=='line' and f['kind']=='arc'
        p,q=f['ends']
        match,=[v for h in native[i]['planes'] for v in h['edges'] if [v['a'],v['b']] in ([p,q],[q,p]) and 'cyl' in v]
        c=match['cyl']
        assert c['shared'] and c['steps']==1 and c['uses']==4
        O=f['center'];r=f['radius'];sense=f['normal'][2]
        assert abs(sense)==1 and O[:2]==c['center'][:2] and abs(r-c['radius'])<=1e-14*r
        turns.append(sense)
        assert math.dist(f['cc'],O)<1e-12 and abs(f['occt']-r)<1e-14
        def angle(v):
            x,y=p[0]-O[0],p[1]-O[1]
            a,b=v[0]-O[0],v[1]-O[1]
            return sense*math.atan2(x*b-y*a,x*a+y*b)
        phi=angle(q)
        points=sorted([v for v in extra if v[2]==p[2]],key=angle)
        assert len(points)==8 and 0<phi<.01 and all(0<angle(v)<phi for v in points)
        gaps=[abs(angle(v)/phi-k/9) for k,v in enumerate(points,1)]
        chain=[p]+points+[q]
        length=sum(math.dist(u,v) for u,v in zip(chain,chain[1:]))
        residual=max(abs(math.dist(v,O)-r) for v in chain)
        rims.append(dict(id=i,old=e['id'],edge=f['id'],radius=r,sweep=phi,width=r*phi,occt_error=abs(f['length']/(r*phi)-1),reader_error=abs(length/(r*phi)-1),station=max(gaps),residual=residual))
    assert sorted(turns)==[-1.,1.]
placed_ids={r['id'] for r in rows('closure')}
out['rims']=dict(ids=changed,n=len(rims),after_cut=sum(str(x['id']) in placed_ids for x in rims),extra_samples=len(rims)*8,mins={k:min(z[k] for z in rims) for k in ['width','sweep']},maxima={k:max(z[k] for z in rims) for k in ['width','sweep','occt_error','reader_error','station','residual']})
assert len(rims)==58 and max(out['rims']['maxima'][k] for k in ['occt_error','reader_error','station'])<.001
out['changed']=paired((old[i]['direct']['properties'],new[i]['direct']['properties']) for i in changed)
v0=rows('supports-new',j);v1=rows('supports-new')
assert [r['id'] for r in v0]==[r['id'] for r in v1]
assert all(e['dc']==e['dr']==0 for x in v1 for e in x['rims'])
out['support_counts']=[sum(len(x['rims']) for x in v) for v in [v0,v1]]
c=rows('closure')
assert len(c)==78
for r,x in zip(c,rows('closest',u),strict=True):
    assert r['id']==x['id'] and r['sha']==next(z['sha'] for z in shapes[1] if z['id']==r['id'])
    if int(r['id']) not in changed:assert r==dict(id=x['id'],**x['base'])
v=[e for r in c for e in r['inspection']['edges']]
assert len(v)==2340
out['closure']=dict(edges=len(v),faces=sum(len(x['inspection']['loops']) for x in c),uses=sum(len(e['uses']) for e in v),
    inside=max(e['inside'] for e in v),closest=max(max(e['ab'],e['ba']) for e in v),end=max(peak(e['ends']) for e in v),
    loop=max(max(f['gap'].values()) for r in c for f in r['inspection']['loops']),
    area=max(peak(r['flux']['closure']) for r in c),sensitivity=max(r['joined']['sensitivity'] for r in c),
    joined_sensitivity=max(r['joined']['joined_sensitivity'] for r in c),
    quadrature=max(abs(x-y) for r in c for x,y in zip(r['flux']['flux'],r['flux']['half'])),
    independent=terms([r['flux']['flux'] for r in c]),joined=terms([r['joined']['after'] for r in c]),
    direct=terms([r['direct']['errors'] for r in c]),inverse=terms([r['inverse']['errors'] for r in c]))
assert max(out['closure'][k] for k in ['inside','closest','end'])<1e-8 and out['closure']['quadrature']<1e-10
assert out['primary']['lost']==out['primary']['gain']==0
out['miss']=[r['id'] for r in c if r['inverse']['peak']>1e-8]
assert out['miss']==json.load(open(u/'summary.json'))['miss']
for key in ['planes-old','planes-new']:
    v=rows(key)
    assert len(v)==78
    result={}
    for label in list(v[0])[3:]:
        trials=[x[label].get('inverse',x[label]) for x in v]
        assert all(x['valid'] and x['solids']==1 for x in trials)
        result[label]=terms([x['errors'] for x in trials])
    result['delta']=paired((x['world']['inverse']['peak'],x['corrected']['inverse']['peak'])for x in v)
    result['displacement']=max(abs(o['shift']) for x in v for o in x['offset'])
    result['residual']=max(abs(o['residual']) for x in v for o in x['offset'])
    out[key]=result
    for r0,w in zip(rows('rounding',u),v,strict=True):
        if key=='planes-old':assert r0['plane']==w['all']
        assert w['all']==w['sides'] and w['cap']==w['local']
    out['distances']={}
    for group in ['cap','side','oblique']:
        subset=[x for r in v for x in r['native'] if x['kind']==group]
        out['distances'][group]=dict(n=len(subset),shift=max(abs(x['normal']) for x in subset),residual=max(abs(x['remainder']) for x in subset))
        for tag in ['line','cylinder']:
            uses=[u for x in subset for u in x['edges'].get(tag,[])]
            out['distances'][group][tag]=dict(n=len(uses),**{k:max(peak(e[k]) for e in uses) for k in ['local','world','corrected']})
v=rows('randomized')
assert len(v)==120
for x in v:
    if 'refusal' in x['base']:assert x['base']==x['candidate']
    else:
        assert all(x[k]['valid'] and x[k]['solids']==x[k]['shells']==1 for k in ['base','candidate'])
    if x['base']!=x['candidate']:
        for k,kind in [('base','LINE'),('candidate','CIRCLE')]:
            assert [t['kind'] for t in x[k]['short']]==[kind,kind]
q=[x for x in v if x['base']!=x['candidate']]
out['random']=dict(n=len(v),refused=sum('refusal' in x['base'] for x in v),changed=len(q),tilted=sum(bool(x['angle']) for x in q),
    length=max(e['error'] for x in q for e in x['candidate']['short']),radius=max(abs(e['radius']/x['parameters'][0]-1) for x in q for e in x['candidate']['short']))
assert out['random']['length']<.01
read=rows
a=new
describe=stats
A=rows('new',j)
def errors(data):
    return {**describe([r['peak'] for r in data]),'miss_by_term':[sum(r['errors'][i]>1e-8 for r in data) for i in range(10)]}
P=read('placements')
C=read('caps')
B=read('new')
assert len(P)==len(C)==78 and len(A)==len(B)==390
I=[[float(i==j) for j in range(4)] for i in range(4)]
fields=('world','local','axis','mapped','assembly')
for j,(p,c) in enumerate(zip(P,C)):
    assert c['id']==p['id']
    assert p['world']['phys']['peak']==a[int(p['id'])]['direct']['properties']
    prev,now=[dict(zip(fields,src[5*j:5*j+5])) for src in (A,B)]
    assert now['mapped']==prev['mapped'] and now['mapped']['report_error']=='No solids found in STEP file'
    T=[r.copy() for r in I];T[0][3]=p['x']
    for key in fields:
        v=now[key];u=prev[key]
        assert u['mode']==v['mode']==key and u['id']==v['id']==p['id']
        if key=='mapped':continue
        assert v['skipped']==u['skipped']==0 and len(v['solids'])==1
        body=v['solids'][0]['body']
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
splits=read('split')
assert len(splits)==78
out['split']={}
for f in list(splits[0])[1:]:
    assert all(v[f]['valid'] and v[f]['physical']['valid'] and v[f]['solids']==1 for v in splits)
    out['split'][f]=paired((v['1.0']['physical']['peak'],v[f]['physical']['peak']) for v in splits)
assert [r['1.0']['physical'] for r in splits]==[x['inverse'] for x in read('closure')]
assert [r['0.0']['physical'] for r in splits]==[x['axis']['phys'] for x in P]
paired_run=read('paired-export')
separate=read('second')
assert len(paired_run)==6*29 and len(separate)==2*len(paired_run)
extensions=paired_run[0]['extensions']
assert extensions[0]!=extensions[1]
files=[{x['id']:x['sha'] for x in data} for data in shapes]
for v in paired_run:
    assert v['extensions']==extensions and [a[v['id']] for a in files]==v['sha']
    assert int(v['id']) in changed and all(len(x)==31 for x in v['ns'])
for v in separate:
    assert v['sha256']==files[extensions.index(v['extension'])][v['id']] and len(v['ns'])==31
out['timing']=dict(extensions=extensions,bytes=[median(v['size'] for v in separate if v['extension']==e) for e in extensions],separate_us=[median(median(v['ns']) for v in separate if v['extension']==e)/1000 for e in extensions],
  paired_us=[median(median(x['ns'][k]) for x in paired_run)/1000 for k in (0,1)],ratio=median(median(x['ns'][1])/median(x['ns'][0]) for x in paired_run))
print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
