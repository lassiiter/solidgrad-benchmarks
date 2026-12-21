"""One-sided continuous limits. Extrapolate each side independently."""
from pathlib import Path
import sys, json
import numpy as np
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,trial,load
d=Path(__file__).parent
controls={tuple(x['theta']):x for x in map(json.loads,open(d/'control.jsonl'))}
def evaluate(p,t,n,sign,j,ref):
    # h, 2h, 3h and 4h are well outside the 1e-6 mm clearance even
    # for angular motion. Check both limits of the full 10 by 4 map.
    step=sign*(.002 if j==2 else .0002)
    samples=[]
    for i in range(5):
        u=t.copy()
        u[j]+=step*i
        h=p.capture(u,n)
        y=h.plate_moments()+h.plate_inertia()
        jac=np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T
        vjp=h.plate_inertia_pullback(load.tolist())
        if i:h.check_mesh_motion()
        samples.append((np.array(y),jac,np.array(vjp)))
    y,jac,vjp=[np.array(x) for x in zip(*samples)]
    # Quartic interpolant derivative using only samples from one side.
    fd=((-25*y[0]+48*y[1])-36*y[2]+16*y[3]-3*y[4])/(12*step)
    def limit(z):return 4*z[1]-6*z[2]+4*z[3]-z[4]
    expected=np.array(ref['jac'])
    return dict(step=step,fd=error(fd,expected[:,j]),jac=error(limit(jac),expected),
                loss=error(limit(vjp),load@expected[4:]),native=error(limit(jac),jac[0]))
for x in map(json.loads,open(d/'input.jsonl')):
    if x['group']!='junction':continue
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta']
    ref=controls[tuple(t)]
    for n in [48,128]:
        for j in range(4):
            for sign in [-1,1]:
                print(json.dumps(dict(id=x['id'],n=n,j=j,sign=sign,**trial(evaluate,p,t,n,sign,j,ref)),allow_nan=False),flush=True)
