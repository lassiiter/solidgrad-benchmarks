"""Diagnostic only. Isolate one rounding step at known STEP points. Retain the local directions."""
from trace import *
from decimal import Decimal, localcontext
def groups(raw):
    ent,ref,pos,faces,edges=parse(raw)
    out=defaultdict(set)
    for j,e in ent.items():
        if e.startswith('VERTEX_POINT'):out['vertex'].add(ref(j)[0])
        if e.startswith('LINE'):out['line'].add(ref(j)[0])
        if e.startswith(('CIRCLE','CYLINDRICAL_SURFACE','PLANE')):
            out['plane' if e.startswith('PLANE') else 'center'].add(ref(ref(j)[0])[0])
        if 'B_SPLINE_CURVE(' in e:out['spline'].update(ref(j))
    assert sum(map(len,out.values()))==len(set.union(*out.values()))
    assert set.union(*out.values())=={j for j,e in ent.items() if e.startswith('CARTESIAN_POINT')},(out,raw[:100])
    return out
def altered(raw,dx,which):
    def repl(m):
        if int(m[1]) not in which:return m[0]
        with localcontext() as ctx:
            ctx.prec=80
            x=Decimal(float(m[3]));delta=Decimal(dx)
            y=Decimal(float(x+delta))-delta
        return m[0].replace(m[3]+',',f'{float(y):.16E},',1)
    return re.sub(r"#(\d+) = (CARTESIAN_POINT\('', *\()([-+0-9.E]+),",repl,raw)
def experiment(x,z):
    a=z['local'];dx=x['x'];sets=groups(a)
    order=['vertex','line','plane','center','spline']
    out=dict(id=x['id'],groups={k:len(v) for k,v in sets.items()})
    for keys in [[],*[[k] for k in order],order,['line','plane'],['vertex','line','plane'],['vertex','center','spline']]:
        w=altered(a,dx,set().union(*(sets[k] for k in keys)))
        out['+'.join(keys) or 'local']=check(x,shape(w))
    out['forward']=check(x,shape(shift(a,dx)).translate((-dx,0.,0.)))
    out['world_localized']=check(x,shape(shift(z['world'],-dx)))
    return out
if __name__=='__main__':
    for x,z in inputs():print(json.dumps(experiment(x,z),allow_nan=False),flush=True)
