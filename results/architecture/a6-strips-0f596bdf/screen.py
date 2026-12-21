"""Use both capture grids. Inspect direct and captured native exports with OCCT."""
from pathlib import Path
import json,sys,tempfile,math
import cadquery as cq
import numpy as np
from solidgrad import _solidgrad as sg
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import error,trial,load,mesh,coords,measure
d=Path(__file__).parent
refs={tuple(x['theta']):x for x in map(json.loads,open(d/'control.jsonl'))}
def exchange(raw,path,ref):
    path.write_bytes(raw)
    s=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    v=measure(s)
    ys=[vtx.toTuple()[1] for edge in s.Edges() if edge.geomType()=='LINE' and abs(edge.Length()-10.)<1e-7
        for vtx in edge.Vertices()[:1] if abs(vtx.toTuple()[0]-20)<1e-7 and .1<vtx.toTuple()[1]<14.9]
    return dict(valid=v['valid'],solids=v['solids'],faces=len(s.Faces()),shortest=min(e.Length() for e in s.Edges()),
           roots=len(ys),mouth=max(min(abs(a-b) for b in ys) for a in ref['mouth']),
           bounds=error(v['bounds'],[0,0,0,20,15,10]),values=error(v['values'],ref['values']))
def run(x,path):
    p=sg.Program.from_json(json.dumps(x['spec']))
    t=x['theta']
    ref=refs[tuple(t)]
    out={'id':x['id'],'direct':trial(lambda:exchange(p.export_step_bytes(t),path,ref))}
    def capture(n):
        h=p.capture(t,n)
        def moments():
            a=h.plate_moments()+h.plate_inertia()
            b=np.column_stack((h.plate_moments_jacobian(),h.plate_inertia_jacobian())).T
            c=h.plate_inertia_pullback(load.tolist())
            return dict(values=error(a,ref['values']),jac=error(b,ref['jac']),signed=error(c,load@ref['jac'][4:]))
        def jvp():
            v=coords(h.vertices_f64_bytes())
            ids=np.flatnonzero((abs(v[:,0]-20)<1e-11)&(v[:,1]>.1)&(v[:,1]<14.9))
            owner=np.argmin(abs(v[ids,1,None]-ref['mouth']),axis=1)
            assert sorted(owner)==[0,0,1,1],owner
            vel=np.stack([coords(h.forward_velocities_bytes(i)) for i in range(4)])
            refv=np.zeros_like(vel[:,ids])
            refv[:,:,1]=np.array(ref['motion'])[owner].T
            weights=np.cos(np.arange(v.size).reshape(v.shape)*.31)/len(v)
            g=h.backward_bytes(weights.tobytes())[0]
            normals=coords(h.corner_normals_f64_bytes())
            normal_weights=np.sin(np.arange(normals.size).reshape(normals.shape)*.24)/len(normals)
            gn=h.backward_with_normals_bytes(bytes(v.nbytes),normal_weights.tobytes())[0]
            assert np.isfinite(gn).all()
            return dict(root=error(v[ids,1],np.array(ref['mouth'])[owner]),rates=error(vel[:,ids],refv),
                        adjoint=error(g,(vel*weights).sum(axis=(1,2))),normal=gn)
        return dict(step=trial(lambda:exchange(h.export_step_bytes(),path,ref)),mesh=trial(mesh,h),stats=trial(h.analytical_seeding_stats),
                    rate=trial(moments),preflight=trial(h.check_mesh_motion),motion=trial(jvp),
                    zero=trial(lambda:h.backward_bytes(bytes(h.num_vertices*24))[0]))
    for n in [48,128]:out[str(n)]=trial(capture,n)
    return out
with tempfile.TemporaryDirectory() as tmp:
    for x in map(json.loads,open(d/'input.jsonl')):
        if len(sys.argv)>1 and not x['id'].startswith(sys.argv[1]):continue
        print(json.dumps(run(x,Path(tmp)/'part.step'),allow_nan=False),flush=True)
