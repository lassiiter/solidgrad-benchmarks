from pathlib import Path
import tempfile,json,sys
import numpy as np
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,mesh,trial,step,motion,load
d=Path(__file__).parent
refs={tuple(x['theta']):x for x in map(json.loads,open(d/'control.jsonl'))}
def run(x,n,path):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta']
    ref=refs[tuple(t)]
    row=dict(id=x['id'],n=n,group=x['group'],direct=trial(lambda:step(p.export_step_bytes(t),path,ref)))
    try:h=p.capture(t,n)
    except Exception as e:return dict(**row,failure=repr(e)[:300])
    row.update(mesh=trial(mesh,h),stats=trial(h.analytical_seeding_stats),step=trial(lambda:step(h.export_step_bytes(),path,ref)))
    def values():
        return error(h.plate_moments()+h.plate_inertia(),ref['values'])
    def rates():
        return error(np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T,ref['jac'])
    def reverse():
        g=h.plate_inertia_pullback(load.tolist())
        v=np.array([h.plate_inertia_pullback(l.tolist()) for l in np.eye(6)])
        return dict(signed=error(g,load@ref['jac'][4:]),rows=error(v,ref['jac'][4:]))
    row.update(values=trial(values),jac=trial(rates),reverse=trial(reverse))
    if row['group']!='junction':
        row['motion']=trial(motion,h,p,np.array(t),n,ref)
    else:
        row['mesh_rate']=trial(lambda:len(h.forward_velocities_bytes(3)))
    return row
with tempfile.TemporaryDirectory() as folder:
    for row in map(json.loads,open(d/'input.jsonl')):
        for n in [48,128]:
            print(json.dumps(run(row,n,Path(folder)/'test.step'),allow_nan=False),flush=True)
