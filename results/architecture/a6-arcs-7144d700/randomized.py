"""Pair native builds across angular and linear thresholds on the same edited programs."""
from frames import *
from design import make,const
import random,time,importlib.util
exec((d/'paired_export.py').read_text().split('ids=')[0])
rng=random.Random(152)
def cases():
    for j in range(120):
        r=[.0005,.001,.01,.2,1.,10.,100.,250.,500.,1000.][j%10]
        k=(-1,1)[(j//10)%2]
        angle=rng.uniform(6.,36.)
        gap=[1.01e-7,2.e-7,4.e-7,6.e-7,8.e-7,9.9e-7][j//20]
        dx=rng.choice([-1.,1.])*min(1e5,r*10.**rng.uniform(4.,8.))
        a=math.radians(angle)
        delta=-gap*math.cos(a)
        split=bool(rng.randrange(2));order=rng.choice(['tool','sketch'])
        x=make(j,r,dx,k,split,order,delta,'after')
        x['theta'][2:]=[angle,r*(10-k*math.sin(a)-3*math.cos(a))+delta]
        tilt=rng.choice([-57.,-22.,0.,0.,31.,73.])
        if tilt:
            spec=x['spec'];nodes=spec['nodes'];last=nodes.pop()
            nodes.append(dict(op='rotate',x_deg=const(tilt),y_deg=const(0.),z_deg=const(0.),target=last['target']))
            last['target']+=1;nodes.append(last);spec['output']+=1
        width=r*(math.asin(k*math.sin(a)-delta/r)-math.asin(k*math.sin(a)))
        yield x,tilt,width
def trial(m,x,tilt,width):
    p=m.Program.from_json(json.dumps(x['spec']))
    t=x['theta']
    try:h=p.capture(t,48)
    except Exception as e:return dict(refusal=str(e))
    try:
        data=p.export_step_bytes(t)
        assert data==h.export_step_bytes()
        a=shape(data.decode())
        b=a.translate((-x['x'],0.,0.))
        if tilt:b=b.rotate((0.,0.,0.),(1.,0.,0.),-tilt)
        short=[e for e in b.Edges() if e.Length()<1.1e-6]
        return dict(sha=hashlib.sha256(data).hexdigest(),valid=a.isValid() and b.isValid(),solids=len(b.Solids()),shells=len(b.Shells()),short=[dict(kind=e.geomType(),radius=e.radius() if e.geomType()=='CIRCLE' else None,length=e.Length(),error=abs(e.Length()/width-1)) for e in short])
    except Exception as e:return dict(error=str(e))
for x,tilt,width in cases():
    print(json.dumps(dict(id=x['id'],parameters=x['theta'],order=x['order'],split=x['split'],k=x['k'],offset=x['x'],angle=tilt,width=width,base=trial(old[0],x,tilt,width),candidate=trial(new[0],x,tilt,width)),allow_nan=False),flush=True)
