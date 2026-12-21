import re, math, json
from flux import *
from diagnose import points,refs as ids
def triple(v):return ', '.join(f'{x:.16E}' for x in v)
def align(raw,axis='X',signed=True):
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',raw,re.M)}
    for j,e in list(entries.items()):
        if not e.startswith('PLANE'):continue
        a,b,c=ids(entries[ids(e)[0]])
        n=points(entries[b])
        if abs(n[2])<.9999999999:continue
        if not signed and n[2]<0:
            entries[b]="DIRECTION('', (0., 0., 1.))"
            for f,t in list(entries.items()):
                if t.startswith('ADVANCED_FACE') and ids(t)[-1]==j:
                    entries[f]=t.replace('.T.', '.F.') if '.T.' in t else t.replace('.F.', '.T.')
        if axis=='X':base=[1.,0.,0.]
        elif axis=='Y':base=[0.,1.,0.]
        else:base=[math.cos(axis),math.sin(axis),0.]
        entries[c]=f"DIRECTION('', ({triple(base)}))"
    return re.sub(r'^#(\d+) = (.*);',lambda m:'#'+m[1]+' = '+entries[int(m[1])]+';',raw,flags=re.M)
def sample(x,raw):
    a=shape(raw)
    b=a.translate((-x['x'],0.,0.))
    z=check(x,b)
    z['terms']=errors(gprops(b,x['scale']),np.array(refs[tuple(x['theta'])]['values'])).tolist()
    return z
if __name__=='__main__':
    for x,items in inputs():
        if int(x['id']) not in (320,328,330,334,336) and x['scale']!=.001:continue
        raw=items['world']
        z=dict(id=x['id'],base=sample(x,raw))
        for axis in ('X','Y',math.pi/4):
            for sign in [True,False]:z[str(axis)+str(int(sign))]=sample(x,align(raw,axis,sign))
        print(json.dumps(z),flush=True)
