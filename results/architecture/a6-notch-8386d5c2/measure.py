"""Run from the SolidGrad root with the archived inputs beside it."""
import gzip
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
import numpy as np
from solidgrad import _solidgrad as sg

wall = Path('../solidgrad-benchmarks/results/architecture/a6-wall-955e49f1')
sys.path.insert(0, str(wall))
from control import measure

refs = {tuple(r['theta']): r for r in map(json.loads,open(wall/'control.jsonl'))}
load = np.array([.3, -.7, .4, -.2, .8, -.5])


def error(a,b):
    x,y = np.asarray(a), np.asarray(b)
    assert x.shape==y.shape and np.isfinite(x).all() and np.isfinite(y).all()
    return float(np.max(abs(x-y)/np.maximum(1.,abs(y)), initial=0.))


def coords(buf):
    return np.frombuffer(buf,'d').reshape(-1,3)


def mesh(h):
    v = coords(h.vertices_f64_bytes())
    f = np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    a,b,c = v[f].transpose(1,0,2)
    n = np.cross(b-a,c-a)
    e = {(int(x),int(y)) for tri in f for x,y in zip(tri,np.roll(tri,-1))}
    paired = len(e)==3*len(f) and all(x!=y and (y,x) in e for x,y in e)
    return dict(vertices=len(v),faces=len(f),paired=paired,
                min_area=float(np.linalg.norm(n,axis=1).min()/2),
                volume=float(np.sum(n*a)/6))


def step(raw,path,ref):
    path.write_bytes(raw)
    s = cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    m = measure(s)
    return dict(valid=m['valid'], solids=m['solids'], bounds=error(m['bounds'],[0,0,0,20,15,10]),
                mouth=error(m['mouth'],ref['mouth']), values=error(m['values'],ref['values']))


def motion(h,p,t,n,ref):
    v = coords(h.vertices_f64_bytes())
    j = np.stack([coords(h.forward_velocities_bytes(i)) for i in range(4)])
    ids = np.flatnonzero((abs(v[:,0]-20.)<1e-8)&(v[:,1]>.1)&(v[:,1]<14.9))
    assert len(ids)==4
    owner = np.argmin(abs(v[ids,1,None]-np.array(ref['mouth'])),axis=1)
    assert sorted(owner)==[0,0,1,1]
    target = np.zeros((4,len(ids),3))
    target[:,:,1] = np.array(ref['motion'])[owner].T
    w = np.cos(np.arange(v.size).reshape(v.shape)*.31)/len(v)
    normal = coords(h.corner_normals_f64_bytes())
    q = np.sin(np.arange(normal.size).reshape(normal.shape)*.24)/len(normal)
    g,_ = h.backward_bytes(w.tobytes())
    gn,_ = h.backward_with_normals_bytes(bytes(v.nbytes),q.tobytes())
    row = dict(roots=error(v[ids,1],np.array(ref['mouth'])[owner]),
               rates=error(j[:,ids],target),adjoint=error(g,(j*w).sum(axis=(1,2))),edits=[])
    for dt in (1e-6,1e-7):
        edits = []
        for k,d in enumerate(np.eye(4)*dt):
            xs = [(t+sign*d).tolist() for sign in (1,-1)]
            caps = [p.capture(x,n) for x in xs]
            same = all(h.same_mesh_layout(c) for c in caps)
            def central(pair):
                a,b = [coords(x) for x in pair]
                return (a-b)/(2*dt)
            frozen = central([h.evaluate_frozen_f64_bytes(x) for x in xs])
            dn = central([h.evaluate_frozen_normals_f64_bytes(x) for x in xs])
            m = np.array([c.plate_moments()+c.plate_inertia() for c in caps])
            r = dict(layout=same,frozen=error(frozen,j[k]),
                     normal=error(gn[k],(dn*q).sum()),
                     continuous=error((m[0]-m[1])/(2*dt),np.transpose(ref['jac'])[k]))
            if same:
                fresh = central([c.vertices_f64_bytes() for c in caps])
                r.update(fresh=error(fresh,j[k]))
            edits.append(r)
        row['edits'].append(edits)
    return row


def trial(fn,*args):
    try:
        return fn(*args)
    except Exception as e:
        return dict(failure=repr(e)[:300])


def run(row,n,path):
    t = np.array(row['theta'])
    p = sg.Program.from_json(json.dumps(row['spec']))
    h = p.capture(t.tolist(),n)
    rec = dict(built=True,mesh=trial(mesh,h),stats=trial(h.analytical_seeding_stats))
    ref = refs.get(tuple(t))
    if ref:
        rec['step'] = trial(lambda:step(h.export_step_bytes(),path,ref))
        rec['direct'] = trial(lambda:step(p.export_step_bytes(t.tolist()),path,ref))
        if ref['mouth']:
            rec['motion'] = trial(motion,h,p,t,n,ref)
        try:
            v = h.plate_moments()+h.plate_inertia()
            j = np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T
            grad = h.plate_inertia_pullback(load.tolist())
            rows = np.array([h.plate_inertia_pullback(x.tolist()) for x in np.eye(6)])
            rec['errors'] = dict(values=error(v,ref['values']), jac=error(j,ref['jac']),
                reverse=error(rows,ref['jac'][4:]), signed=error(grad,load@ref['jac'][4:]),
                adjoint=error(grad,load@j[4:]))
        except Exception as e:
            rec['failure'] = repr(e)[:300]
    return rec


if __name__=='__main__':
    with TemporaryDirectory() as d:
        for row in map(json.loads,gzip.open(wall/'input.jsonl.gz')):
            for n in (48,128):
                result = trial(run,row,n,Path(d)/'slot.step')
                print(json.dumps(dict(id=row['id'],n=n,**result),allow_nan=False),flush=True)
