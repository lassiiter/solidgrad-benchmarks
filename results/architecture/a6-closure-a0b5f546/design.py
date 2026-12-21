"""Translate stock and cutter before cutting, or place the finished local cut."""
from pathlib import Path
from copy import deepcopy
import json,math
d=Path(__file__).parent
rows={tuple(x[k] for k in ['k','split','order']):x['spec'] for x in map(json.loads,open(d/'input.jsonl')) if x['theta'][2]==15}
def const(x):return dict(op='const',value=x)
def translate(i,x):
    return dict(op='translate',target=i,x=const(x),y=const(0.),z=const(0.))
def change(p,s,x):
    if isinstance(p,list):
        for v in p:change(v,s,x)
    if isinstance(p,dict):
        if p.get('op')=='const' and p['value'] in (10.,7.5):
            p['value']=p['value']*s+(x if p['value']==10 else 0)
        else:
            for v in p.values():change(v,s,x)
def make(i,s,x,k,split,order,delta,place):
    spec=deepcopy(rows[k,split,order])
    nodes=spec['nodes']
    cut=nodes.pop()
    dx=x if place=='before' else 0.
    for z in nodes:
        if z['op']=='extrude':
            for v in z['direction']:v['b']['value']*=s
            if order=='sketch':change(z['profile']['segments'],s,dx)
        elif z['op']=='translate':
            z['z']['value']*=s
            if order=='tool':
                z['x']['a']['value']=10*s+dx
                z['y']['value']*=s
        elif z['op']=='cube':
            for name in ('sx','sy','sz'):z[name]['value']*=s
    if dx:
        nodes.append(translate(cut['a'],dx))
        cut['a']=len(nodes)-1
    nodes.append(cut)
    if place=='after':nodes.append(translate(len(nodes)-1,x))
    spec['output']=len(nodes)-1
    a=math.radians(15.)
    t=[s,6*s,15.,s*(10-k*math.sin(a)-3*math.cos(a))+delta]
    end=dx+10*s+t[3]+3*s*math.cos(a)+k*s*math.sin(a)
    return dict(id=str(i),scale=s,x=x,k=k,split=split,order=order,delta=delta,place=place,gap=dx+20*s-end,theta=t,spec=spec)
if __name__=='__main__':
    unique={}
    def add(*args):unique.setdefault(args,len(unique))
    for pair in map(json.loads,open(d/'before.jsonl')):
        add(pair['scale'],pair['x'],1,False,'tool',pair['delta'],'before')
    for s in (.001,1.,1000.):
        for k,split,order in rows:
            for v in (-5e-7,-1e-7,-9e-8,5e-7):
                for place in ['before','after']:add(s,1e5,k,split,order,v,place)
    for x in (-1e5,0.,1000.,1e4,5e4,99999.,100001.,2e5,1e6,1e7,1e8):
        for k in (1,-1):
            for v in (-1e-7,-9e-8):
                for place in ['before','after']:add(1.,x,k,False,'tool',v,place)
    for args,i in unique.items():print(json.dumps(make(i,*args)))
