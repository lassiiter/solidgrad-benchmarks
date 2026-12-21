from candidates import *
def chart(raw,axis,sense):
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',raw,re.M)}
    def triple(v):return ', '.join(f'{x:.16E}' for x in v)
    for j,e in list(entries.items()):
        if not e.startswith('EDGE_CURVE'):continue
        p,q,i=ids(e)
        if not entries[i].startswith('CIRCLE'):continue
        a,b,c=ids(entries[ids(entries[i])[0]])
        ctr=np.array(points(entries[a]))
        direction=points(entries[b])[2]
        start=points(entries[ids(entries[p])[0]])
        end=points(entries[ids(entries[q])[0]])
        base=start if direction>0 else end
        radial=np.array(base)-ctr
        if sense and direction<0:
            entries[b]="DIRECTION('', (0., 0., 1.))"
            entries[j]=e.replace('.T.', '.F.')
        if axis=='shared':
            entries[c]=f"DIRECTION('', ({triple(radial/np.linalg.norm(radial))}))"
        if axis=='x':entries[c]="DIRECTION('', (1., 0., 0.))"
    return re.sub(r'^#(\d+) = (.*);',lambda m:'#'+m[1]+' = '+entries[int(m[1])]+';',raw,flags=re.M)
for x,b in zip(programs,rows('before'),strict=True):
    if b.get('direct',{}).get('properties',0)<=1e-8:continue
    raw=export(x)
    rec=dict(id=x['id'])
    for axis in ['shared','x']:
        for sense in [0,1]:
            key=axis+str(sense)
            try:
                a=shape(chart(raw,axis,sense))
                rec[key]=check(x,a.translate((-x['x'],0.,0.)))
            except Exception as e:rec[key]={'error':str(e)}
    print(json.dumps(rec),flush=True)
