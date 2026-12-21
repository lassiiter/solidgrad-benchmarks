"""Same-plan rigid translation check, both retained and value-only captures."""
import json,random,sys
from pathlib import Path
import numpy as np
import solidgrad as sg
from solidgrad import _solidgrad as native
d=Path(__file__).parent
def shapes(m):
    yield 'block',m.cube(10.,8.,6.)
    yield 'prism',m.prism(7,3.,5.)
    yield 'cylinder',m.cylinder(3.,5.)
    yield 'cone',m.cone(3.,1.6,5.)
    yield 'sphere',m.sphere(3.)
    yield 'torus',m.torus(3.,1.)
    yield 'bore',m.cube(10.,8.,6.)-m.cylinder(1.,8.).translate(4.,3.,-1.)
    yield 'fillet',m.cube(10.,8.,6.).fillet(.6)

def inputs():
    rng=random.Random(140387)
    for i in range(8):
        m=sg.Model()
        name,body=list(shapes(m))[i]
        shift=[m.param(k,0.) for k in 'xyz']
        for j in range(4):
            angles=[rng.uniform(-60,60) for _ in range(3)]
            t=[rng.uniform(-2,2) for _ in range(3)]
            u=[a+rng.uniform(-5e-6,5e-6) for a in t]
            program=m.compile(body.rotate(*angles).translate(*shift))
            for n in (24,64):
                yield dict(id=f'{name}-{j}',spec=json.loads(program.spec_json),theta=t,edit=u,n=n,gap=0.)
def read(b):return np.frombuffer(b,'d').reshape(-1,3)
def attempt(f):
    try:return f()
    except Exception as e:return repr(e)[:240]
def measure(row):
    p=native.Program.from_json(json.dumps(row['spec']))
    t,u=row['theta'],row['edit']
    delta=np.subtract(u,t)
    results=[]
    for keep in [True,False]:
        def check():
            h=p.capture(t,row['n'],retain_for_grad=keep)
            pos=read(h.vertices_f64_bytes())
            normal=read(h.corner_normals_f64_bytes())
            return dict(positions=attempt(lambda:float(np.max(abs(read(h.evaluate_frozen_f64_bytes(u))-pos-delta)))),
                        normals=attempt(lambda:float(np.max(abs(read(h.evaluate_frozen_normals_f64_bytes(u))-normal)))))
        results.append(attempt(check))
    return dict(id=row['id'],n=row['n'],delta=delta.tolist(),retained=results[0],plain=results[1])
for r in inputs():
    print(json.dumps(r if '--inputs' in sys.argv else measure(r),allow_nan=False),flush=True)
