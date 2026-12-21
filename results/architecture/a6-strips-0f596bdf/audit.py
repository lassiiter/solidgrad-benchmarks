"""Recompute all acceptance counts from either the scratch or the archived v1.143 rows."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
import math,json,gzip
import numpy as np
d=Path(__file__).parent
def read(f):
    p=d/(f+'.jsonl')
    with (p.open() if p.exists() else gzip.open(str(p)+'.gz','rt')) as a:
        return list(map(json.loads,a))
def error(a,b):
    a,b=np.asarray(a),np.asarray(b)
    assert a.shape==b.shape
    return float(abs(a-b).max())
def intervals(case,h,ref):
    r,l,a,x=case['theta']
    a=math.radians(a)
    c,s=math.cos(a),math.sin(a)
    beta=math.acos((10-x-l/2*c)/r)
    # Intersect each source interval in its authored CCW traversal,
    # then reverse for the material boundary and compare by source.
    n=2 if case['split'] else 1
    bottom,top=[min(1.,.5+(10-x+v*s)/(c*l)) for v in [-r,r]]
    expected={0:[[bottom,0]],n+1:[[1,1-top]]}
    expected.update({j:[[1,0]] for j in range(n+2,2*n+2)})
    for i in range(n):
        arc=[]
        start=-math.pi/2+i*math.pi/n
        for lo,hi in [(-math.pi/2,-a-beta),(-a+beta,math.pi/2)]:
            u,v=max(0.,(lo-start)*n/math.pi),min(1.,(hi-start)*n/math.pi)
            if v-u>1e-13:arc.append([v,u])
        expected[i+1]=arc
    actual=defaultdict(list)
    for side,idx,span,steps,length in h['intervals']:
        actual[side,idx].append(span)
    assert h['faces']==2+len(h['intervals'])
    assert sorted(h['discarded'])==sorted(j for j,e in expected.items() if not e)
    lo,hi=ref['mouth']
    stock={2:[[0,1]],3:[[0,1]],4:[[0,1]],5:[[0,lo/15],[hi/15,1]]}
    errors=[]
    for side,table in [('Stock',stock),('Tool',expected)]:
        for idx,v in table.items():
            if v: errors.append(error(sorted(actual.pop((side,idx))),sorted(v)))
    assert not actual
    return max(errors)

cases=read('input')
assert len(cases)==len(set(x['id'] for x in cases))==384
ref={tuple(x['theta']):x for x in read('control')}
assert len(ref)==96
report={}
for key,rows in [('direct',[x['occt'] for x in ref.values()]),('scaled',[x['large'] for x in read('large')])]:
    assert len(rows)==96 and all(x['valid'] and x['solids']==1 for x in rows)
    report[key]=dict(outside=sum(r['values']>1e-8 for r in rows),max=max(r['values'] for r in rows))
report['quad']={k:max(x[k] for x in ref.values()) for k in ('quad','quad_jac')}
assert report['scaled']['outside']==0 and max(report['quad'].values())<1e-8
ids=[x['id'] for x in cases]
def aligned(f):
    z=read(f)
    assert ids==[x['id'] for x in z],f
    return z
for tag in ('before','verified'):
    peak=defaultdict(float)
    groups=defaultdict(list)
    count=Counter()
    shortest=1.
    for row,screen,native,heap,clock in zip(cases,aligned('before' if tag=='before' else 'verified'),aligned(tag+'-native'),aligned(tag+'-heap'),aligned(tag+'-time')):
        delta=row['delta']
        old=abs(delta)>1e-6
        supported=old or (tag=='verified' and (delta>0 or delta<=-5e-7))
        built=supported or row['k']<0
        group='original' if old else ('recovered' if (delta>0 or delta<=-5e-7) else 'unresolved')+(' positive k' if row['k']>0 else ' negative k')
        assert built==heap['ok']==clock['ok'] and len(clock['ns'])==11 and heap['residual']==0
        groups[group].append((median(clock['ns'])/1000,heap['peak'],heap['live']))
        if not built:
            assert 'failure' in native and all('failure' in screen[k] for k in ('direct','48','128'))
            count['rejected']+=1
            continue
        assert native['paired'] and native['min']>0
        count['built']+=1
        if supported:
            assert native['event']==False
            count['supported']+=1
            peak['interval']=max(peak['interval'],intervals(row,native,ref[tuple(row['theta'])]))
            shortest=min(shortest,native['min'])
            if delta<0 and tag=='verified':
                short=[(span,n,length) for op,src,span,n,length in native['intervals'] if length<.0002]
                assert len(short)==1 and short[0][1]==1 and short[0][0][0]>short[0][0][1]
                count['one_chord']+=1
        else:
            assert native['no_history']=='IncompleteLineage'
            count['unverified']+=1
        for step in [screen['direct'],screen['48']['step'],screen['128']['step']]:
            assert step['solids']==1 and step['valid'] and step['roots']==2
            for k in ('values','bounds','mouth'):
                peak['step_'+k]=max(peak['step_'+k],step[k])
            count['exchanges']+=1
        for grid in ('48','128'):
            x=screen[grid]
            mesh=x['mesh']
            assert mesh['paired'] and mesh['min_area']>0 and mesh['volume']>0
            count['meshes']+=1
            if supported:
                assert x['stats']['local_probe_steps']==x['stats']['full_fallback_params']==0
                assert x['stats']['boolean_provenance_steps']==4
                assert x['preflight'] is None and x['zero']==[0.]*4
                for key,items in [('rate',['values','jac','signed']),('motion',['root','rates','adjoint'])]:
                    for k in items:peak[k]=max(peak[k],x[key][k])
            else:
                assert 'failure' in x['rate']
                assert all('uncertified slot' in x[k]['failure'] for k in ['preflight','motion','zero'])
    assert max(peak.values())<=1e-8
    assert count['supported']==(192 if tag=='before' else 320)
    report[tag]=dict(count=count,peak=peak,min_pitch=shortest,build={k:dict(n=len(t),median_us=median(x for x,y,z in t),peak_bytes=median(y for x,y,z in t),live_bytes=median(z for x,y,z in t)) for k,t in groups.items()})
edits=read('verified-edits')
assert len(edits)==640 and {(x['id'],x['n']) for x in edits}=={(x['id'],n) for x in cases if x['delta'] not in (-1e-8,-1e-10) for n in [48,128]}
changes=Counter()
def replay(z,group):
    if z['layout']:
        assert group!='opposite'
        for k in ['positions','normals']:
            peak[k]=max(peak[k],z[k])
        changes[group+'_matched']+=1
    else:
        assert all('failure' in z[k] for k in ['positions','normals'])
        changes[group+'_switched']+=1
fd=defaultdict(list)
peak=defaultdict(float)
for x in edits:
    replay(x['outward'],'same')
    replay(x['opposite'],'opposite')
    assert len(x['edits'])==4
    for e in x['edits']:
        replay(e['plus'],'same')
        replay(e['minus'],'same')
        if e['fd']=='different':changes['fd_unpaired']+=1
        else:fd[x['id'].split('_')[-1]].append(e['fd'])
    assert x['one_sided']<1e-6
    peak['shift_fd']=max(peak['shift_fd'],x['one_sided'])
assert peak['positions']<1e-8 and peak['normals']<1e-8
report['edits']=dict(count=changes,peak=peak,central={k:[len(x),max(x)] for k,x in fd.items()})
report['scale']={}
for x in read('verified-scale'):
    k=f"scale {x['scale']}, x {x['x']}"
    c=report['scale'].setdefault(k,Counter())
    s=x['step']
    m=x['capture']
    c['attempts']+=1
    if s.get('valid') and s.get('solids')==1:c['exchanged']+=1
    elif 'failure' in s:c['refused']+=1
    else:c['wrong_step']+=1
    if 'mesh' in m:
        c['built']+=1
        if not m['mesh'].get('paired'):c['unpaired']+=1
        if m['motion'] is None:c['motion']+=1
print(json.dumps(report,indent=2))
