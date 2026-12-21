"""Audit v1.144. Use either local scratch results or the archived rows."""
import json,gzip,math
from collections import Counter,defaultdict
from statistics import median
from pathlib import Path
d=Path(__file__).parent
def read(name):
    f=d/(name+'.jsonl')
    with f.open() if f.exists() else gzip.open(str(f)+'.gz','rt') as stream:
        return list(map(json.loads,stream))
def keys(x):return [p['id'] for p in x]
def bad_boundary(x):return 'body' in x and not x['body']['paired']
def exchanged(s):return s.get('valid') and s['solids']==s['shells']==1
inputs=read('programs')
assert keys(inputs)==list(map(str,range(337)))
before,after=read('before'),read('after-scale')
assert len(before)==len(after)==65 and [i for i,x in enumerate(after) if x!=before[i]]==[43,44]
assert all(r['step'].get('valid')==True and r['step']['solids']==1 for r in after if 'failure' not in r['step'])
assert sum('failure' not in r['step'] for r in after)==34
assert all('failure' in x['capture'] for x in after if x['x']==1e8)
assert all('open boundary' in after[i]['capture']['failure'] and not before[i]['capture']['mesh']['paired'] for i in [43,44])
base,old,final,new=(read(k) for k in ['base','base-native','after','after-native'])
assert all(keys(x)==keys(inputs) for x in (old,new,base,final))
count=Counter()
peak=defaultdict(float)
ref={tuple(x['theta']):x for x in read('control')}
assert len(ref)==51 and all(y['occt']['valid'] and y['occt']['solids']==1 for y in ref.values())
invalid=[]
blocks=[]
groups=defaultdict(Counter)
def worst(k,val):assert math.isfinite(val);peak[k]=max(peak[k],val)
for r,n,a,x,b in zip(inputs,old,base,new,final):
    key=r['id']
    scale=r['scale']
    g=groups[str(scale)+' '+r['place']]
    g['programs']+=1
    assert x['input_gap']==n['input_gap']
    worst('input_gap_mm',abs(x['input_gap']+r['delta']))
    worst('analytic_projection_mm',abs(r['gap']+r['delta']))
    if bad_boundary(n):
        blocks.append(int(key))
        assert 'open boundary' in x['failure'] and 'open boundary' in x['raw']['failure']
        count['removed']+=1
        g['removed']+=1
        if n['raw']['open']==n['raw']['overused']==0:count['mesh_report_clean']+=1
        if a['48']['motion'] is None:count['prior_motion']+=1
        if exchanged(a['direct']):count['prior_exchange']+=1
    else:
        assert n==x and a==b,key
    if 'failure' in x:
        assert b['refused']==x['failure']
        count['refused' if 'failure' in x['raw'] else 'degradation_rejected']+=1
        continue
    g['built']+=1
    count['built']+=1
    body=x['body']
    assert x['raw']['fidelity']=='Analytic' and body['shells']==body['solids']==1
    assert body['paired'] and body['missing']==body['invalid']==0 and body['min']>0
    v=ref[tuple(r['theta'])]['values'][0]
    ok=body['history']=='Ok(false)'
    count[body['history']]+=1
    for grid in ['48','128']:
        z=b[grid]
        m=z['mesh']
        assert m['paired'] and m['euler']==2 and m['caps'] and m['min_area']>0 and m['local_volume']>0
        assert (z['motion'] is None)==ok
        assert (z['zero']==[0.]*4)==ok
        if not ok:assert 'failure' in z['motion'] and 'failure' in z['zero']
        worst('mesh_volume',abs(m['local_volume']/v-1))
        if type(z['volume'])==float:worst('continuous_volume',abs(z['volume']/v-1))
        count['meshes']+=1
    if not exchanged(b['direct']):invalid.append(int(key))
    for step in [b['direct'],b['48']['step'],b['128']['step']]:
        assert exchanged(step)==exchanged(b['direct'])
        count['valid_step' if exchanged(step) else 'invalid_step']+=1
        for k in ['bounds','volume','properties']:worst('step_'+k,step[k])
        if step['properties']>1e-8:count['step_properties_over_1e-8']+=1
    g['exchange']+=int(bool(exchanged(b['direct'])))
    if b['direct']['properties']>1e-8:g['properties_over_1e-8']+=1
assert count['removed']==28 and count['built']==146 and count['meshes']==292
assert peak['step_volume']<1e-6 and peak['step_bounds']<1e-5
cost={}
sample=read('cost')
assert len(sample)==73
for tag in ['base','after']:
    grouped=defaultdict(list)
    heap,clock=read(tag+'-heap'),read(tag+'-time')
    assert keys(heap)==keys(clock)==keys(sample)
    for x,h,c in zip(sample,heap,clock):
        i=int(x['id'])
        assert h['residual']==0 and len(c['ns'])==11
        assert h['ok']==c['ok']==('body' in (old if tag=='base' else new)[i])
        group='removed' if i in blocks else 'retained' if 'body' in new[i] else 'refused'
        grouped[group].append([median(c['ns'])/1000,h['peak']])
    cost[tag]={k:dict(n=len(v),median_us=median(z[0] for z in v),peak_bytes=median(z[1] for z in v)) for k,v in grouped.items()}
print(json.dumps(dict(count=count,groups=groups,peak=peak,removed=blocks,invalid_step=invalid,cost=cost,
    independent=dict(n=len(ref),properties_over_1e_8=sum(y['occt']['properties']>1e-8 for y in ref.values()),worst_volume=max(y['occt']['volume'] for y in ref.values()),worst_quad=max(y['quad'] for y in ref.values()))),indent=2))
