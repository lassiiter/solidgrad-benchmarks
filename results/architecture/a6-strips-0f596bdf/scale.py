"""Change length scale before placing the complete operand pair. Hold the wall gap in mm."""
import sys,json,math,tempfile
from pathlib import Path
import cadquery as cq
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import trial,mesh
d=Path(__file__).parent
source=open(d/'input.jsonl').readline()
def case(s,dx,delta):
    obj=json.loads(source)
    program=obj['spec']
    nodes=program['nodes']
    for v in nodes[0]['direction']:v['b']['value']*=s
    for v in nodes[3].values():
        if isinstance(v,dict):v['value']*=s
    nodes[2]['x']['a']['value']=10*s+dx
    nodes[2]['y']['value']*=s
    nodes[2]['z']['value']*=s
    if dx:
        nodes.insert(4,dict(op='translate',target=3,**{k:dict(op='const',value=v) for k,v in zip('xyz',(dx,0.,0.))}))
        nodes[5]['a']=4
        program['output']=5
    p=sg.Program.from_json(json.dumps(program))
    a=math.radians(15.)
    t=[s,6*s,15.,s*(10-math.sin(a)-3*math.cos(a))+delta]
    end=dx+10*s+t[3]+3*s*math.cos(a)+s*math.sin(a)
    wall=dx+20*s
    return p,t,wall-end,64*sys.float_info.epsilon*(1+s+math.hypot(wall-s*math.sin(a)+delta,7.5*s+3*s*math.sin(a))+abs(wall)+math.hypot(end,7.5*s+3*s*math.sin(a)-s*math.cos(a)))
def check(p,t,path):
    path.write_bytes(p.export_step_bytes(t))
    a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    return dict(valid=a.isValid(),solids=len(a.Solids()),shortest=min(e.Length() for e in a.Edges()),faces=len(a.Faces()))
def stats(p,t):
    h=p.capture(t,48)
    return dict(mesh=mesh(h),motion=trial(h.check_mesh_motion),volume=trial(lambda:h.plate_moments()[0]/t[0]**3))
with tempfile.TemporaryDirectory() as tmp:
    for s,dx in [(1.,0.),(.001,0.),(1000.,0.),(1.,1e5),(1.,1e8)]:
        for v in [-2e-6,-5e-7,-2e-7,-1.2e-7,-1e-7,-9e-8,-1e-8,-1e-10,0.,1e-10,1e-8,5e-7,2e-6]:
            p,t,gap,bound=case(s,dx,v)
            print(json.dumps(dict(scale=s,x=dx,delta=v,gap=gap,bound=bound,step=trial(check,p,t,Path(tmp)/'test.step'),capture=trial(stats,p,t))),flush=True)
