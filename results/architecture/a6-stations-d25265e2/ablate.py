"""Isolate the effect of one cap replacing its fitted rim with the cylinder intersection."""
from candidates import *
from copy import deepcopy
def read(x,raw):
    dx=x['x'];s=x['scale']
    a=shape(raw)
    q=measure(a.translate((-dx,0.,0.)))
    norm=np.array(q['values'])/np.array([s**i for i in [3,4,4,4]+[5]*6])
    ref=np.array(refs[tuple(x['theta'])]['values'])
    return dict(valid=a.isValid(),solids=len(a.Solids()),difference=((norm-ref)/np.maximum(1,abs(ref))).tolist())
def blend(raw,trial,which):
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',raw,re.M)}
    affected=set()
    for k,v in entries.items():
        if v.startswith('EDGE_CURVE'):
            i=ids(v)[2]
            if not entries[i].startswith('CIRCLE'):continue
            a,b,c=ids(entries[ids(entries[i])[0]])
            if (points(entries[a])[2]>0)==which:affected.update([a,c,i])
    changes={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',trial,re.M)}
    return re.sub(r'^#(\d+) = (.*);',lambda m:'#'+m[1]+' = '+changes[int(m[1])]+';' if int(m[1]) in affected else m[0],raw,flags=re.M)
for idx in [88,96,98,106,328,330]:
    x=programs[idx]
    for factor in [0.125,0.25,0.5,1.,2.,4.]:
        v=deepcopy(x)
        v['x']*=factor
        v['spec']['nodes'][-1]['x']['value']=v['x']
        raw=export(v)
        trial=variant(raw,True,False,True)
        print(json.dumps(dict(id=idx,factor=factor,ulp=math.ulp(v['x'])/x['scale'],old=read(v,raw),low=read(v,blend(raw,trial,False)),high=read(v,blend(raw,trial,True)),both=read(v,trial))),flush=True)
