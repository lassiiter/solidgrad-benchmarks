"""Run from the SolidGrad root with PYTHONPATH=. See PROTOCOL.md."""
import itertools
import json
import random
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
import torch

from validation.adocct import bench

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "a6-inertia-d0023465"))
from formula import indices, reference

WEIGHTS = [.3, -.7, .4, -.2, .8, -.5]


def programs():
    rng = random.Random(137218)
    for i in range(24):
        angle = rng.uniform(-80., 80.)
        radius = rng.uniform(.6, 2.1)
        span = rng.uniform(2., 7.)
        shift = rng.uniform(-1.5, 1.5)
        for cut, split in itertools.product((False, True), repeat=2):
            yield dict(placement=i, q=[radius, span], angle=angle, shift=shift, cut=cut, split=split)


def attempt(function, *args):
    try:
        result = function(*args)
        json.dumps(result, allow_nan=False)
        return result
    except Exception as exc:
        return dict(failure=repr(exc)[:500])


def measure(p, t, n, cap, shared):
    y = p.plate_inertia(t, circle_segments=n, pre_captured=cap, shared_reverse=shared)
    grad, = torch.autograd.grad(t.new_tensor(WEIGHTS) @ y, t, retain_graph=True)
    jac = torch.stack([torch.autograd.grad(z, t, retain_graph=True)[0] for z in y])
    return dict(y=y.tolist(), grad=grad.tolist(), jac=jac.tolist())


def pair(p, t, n, reuse):
    cap = p.capture(t, circle_segments=n) if reuse else None
    out = {key: attempt(measure, p, t, n, cap, shared)
           for key, shared in [('default', False), ('shared', True)]}
    if reuse:
        out['handle'] = attempt(lambda: dict(columns=cap.plate_inertia_jacobian(),
                                             grad=cap.plate_inertia_pullback(WEIGHTS),
                                             moments=cap.plate_moments()))
    return out


def properties(shape, tol):
    props = GProp_GProps()
    achieved = BRepGProp.VolumeProperties_s(shape.wrapped, props, tol)
    mat = props.MatrixOfInertia()
    return dict(tol=tol, achieved=achieved, volume=props.Mass(),
                center=props.CentreOfMass().Coord(),
                y=[mat.Value(i+1, j+1) for i, j in indices])


def exchange(p, t):
    with TemporaryDirectory() as folder:
        path = Path(folder) / "slot.step"
        path.write_bytes(p.capture(t, circle_segments=48).export_step_bytes())
        imported = cq.importers.importStep(str(path))
        shape = cq.Compound.makeCompound(imported.vals())
        bounds = Bnd_Box()
        BRepBndLib.AddOptimal_s(shape.wrapped, bounds, False, False)
        return dict(valid=shape.isValid(), solids=len(shape.Solids()), bounds=bounds.Get(),
                    props=[attempt(properties, shape, tol) for tol in [1e-10, 1e-12, 1e-14]])


def signature(cap):
    s = cap.signature
    return [s.vertices, s.edges, s.faces, s.loops]


def differences(p, t, step):
    base = p.capture(t, circle_segments=48)
    edits = []
    for dt in torch.eye(4, dtype=t.dtype)*step:
        for sign in (1, -1):
            cap = p.capture(t+sign*dt, circle_segments=48)
            edits.append(dict(y=cap.plate_inertia(), counts=signature(cap),
                              same_layout=base.same_mesh_layout(cap)))
    return dict(step=step, counts=signature(base), edits=edits)


def run(spec):
    p = bench.slot_plan(spec, pose=True)
    t = p.initial_theta(dtype=torch.float64)
    assert t.tolist() == [*spec['q'], spec['angle'], spec['shift']]
    f = lambda u: reference(u, spec['cut'])
    return dict(target=f(t).tolist(), rates=torch.autograd.functional.jacobian(f, t).tolist(),
                pairs=[dict(n=n, reuse=reuse, result=attempt(pair, p, t, n, reuse))
                       for n in (48, 128) for reuse in (False, True)],
                step=attempt(exchange, p, t),
                differences=[attempt(differences, p, t.detach(), h) for h in (1e-3, 1e-4, 1e-5)])


if __name__ == "__main__":
    for i, spec in enumerate(programs()):
        print(json.dumps(dict(id=i, spec=spec, outcome=attempt(run, spec)), allow_nan=False), flush=True)
