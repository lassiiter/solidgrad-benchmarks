"""Compare the retained builds against local properties, both grids and direct and captured STEP."""
import json,math,sys,tempfile
from pathlib import Path
import numpy as np
import cadquery as cq
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import trial,mesh,measure,coords,error
d=Path(__file__).parent
ref={tuple(z['theta']):z for z in map(json.loads,open(d/'control.jsonl'))}
def run(x,path):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t,s,dx=x['theta'],x['scale'],x['x']
    r=ref[tuple(t)]
    def check(raw):
        path.write_bytes(raw)
        a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
        b=a.translate((-dx,0.,0.))
        v=measure(b)
        props=[y/s**k for y,k in zip(v['values'],[3,4,4,4]+[5]*6)]
        return dict(valid=a.isValid(),solids=len(a.Solids()),shells=len(a.Shells()),faces=len(a.Faces()),shortest=min(e.Length() for e in a.Edges()),
            bounds=error(np.array(v['bounds'])/s,[0,0,0,20,15,10]),volume=error(props[0],r['values'][0]),properties=error(props,r['values']),local_volume=props[0])
    def capture(n):
        h=p.capture(t,n)
        def topology():
            v=coords(h.vertices_f64_bytes())-[dx,0.,0.]
            f=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
            a,b,c=(v[f]/s).transpose(1,0,2)
            normal=np.cross(b-a,c-a)
            caps=[np.flatnonzero(np.all(abs(y-z)<1e-7,axis=1)) for y,z in [(v[f,2]/s,0.),(v[f,2]/s,10.)]]
            cap_oriented=all(len(idx)>0 and (sign*normal[idx,2]>0).all() for idx,sign in zip(caps,[-1,1]))
            m=mesh(h)
            m.update(local_volume=float((normal*a).sum()/6),euler=len(v)-len(f)/2,caps=cap_oriented)
            return m
        return dict(mesh=trial(topology),step=trial(lambda:check(h.export_step_bytes())),
             motion=trial(h.check_mesh_motion),zero=trial(lambda:h.backward_bytes(bytes(h.num_vertices*24))[0]),
             volume=trial(lambda: h.plate_moments()[0]/s**3))
    return dict(direct=trial(lambda:check(p.export_step_bytes(t))),**{str(n):trial(capture,n) for n in [48,128]})
with tempfile.TemporaryDirectory() as tmp:
    for x,y in zip(map(json.loads,open(d/'programs.jsonl')),map(json.loads,open(d/(sys.argv[1]+'-native.jsonl'))),strict=True):
        assert x['id']==y['id']
        result=trial(run,x,Path(tmp)/'part.step') if 'body' in y else dict(refused=y['failure'])
        print(json.dumps(dict(id=x['id'],**result),allow_nan=False),flush=True)
