"""Trace the change of each cap endpoint and cylindrical support through translation."""
from pathlib import Path
import json,math,numpy as np
d=Path(__file__).parent
from cap_integral import rows, moments, refs, diff
def compare(a,b,x):
    s=x['scale'];dx=x['x']
    def offset(p):return [p[0]+dx,p[1],p[2]]
    def pull(p):return [p[0]-dx,p[1],p[2]]
    def trace(v,w):
        assert len(v)==len(w)
        assert all(offset(p)==q for p,q in zip(v,w))
        delta=[math.dist(p,pull(q))/s for p,q in zip(v,w)]
        return dict(total=len(v),changed=sum(t!=0 for t in delta),peak=max(delta,default=0.))
    def arcs(c):return [e['arc'] for cap in c['caps'] for e in cap['rim'] if e['arc']]
    def limits(c):return [e[k] for cap in c['caps'] for e in cap['rim'] for k in ('a','b')]
    return dict(vertices=trace(a['vertices'],b['vertices']),uses=trace(limits(a),limits(b)),supports=trace(arcs(a),arcs(b)))
def cap(c,x):
    a,b,g,z,t=moments(c,x,32)
    aa,bb,*_=moments(c,x,16)
    ref=refs[tuple(x['theta'])]
    return dict(gap=g,plane=z,rail=t,quad=max(diff(a,aa),diff(b,bb)),error=max(diff(a,ref),diff(b,ref)),sym=diff(a,b))
for x,v,a,b in zip(rows('programs'),rows('local'),rows('local-caps'),rows('caps'),strict=True):
    assert x['id']==v['id']==a['id']==b['id']
    r=dict(id=x['id'],place=x['place'],x=x['x'],scale=x['scale'])
    if 'caps' in a:r['local']=cap(a,v)
    if 'caps' in b:r['world']=cap(b,x)
    if x['place']=='after':
        if 'caps' in a:r.update(compare(a,b,x))
        else:assert 'failure' in b
    print(json.dumps(r))
