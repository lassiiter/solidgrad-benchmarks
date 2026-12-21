"""A6 symmetric slot diagnostic. Use the repository root and PYTHONPATH=."""
from validation.adocct import bench
from formula import reference, indices
import cadquery as cq
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import torch


def external(cap, file):
    file.write_bytes(cap.export_step_bytes())
    shape = cq.importers.importStep(str(file)).val()
    assert shape.isValid() and len(shape.Solids()) == 1
    out = []
    for step in (1e-10, 1e-12, 1e-14):
        props = GProp_GProps()
        achieved = BRepGProp.VolumeProperties_s(shape.wrapped, props, step)
        mat = props.MatrixOfInertia()
        out.append(dict(tol=step, achieved=achieved, m=[mat.Value(i+1, j+1) for i, j in indices]))
    return out


def run(c, archived, folder):
    p, t = bench.program(c)
    f = lambda u: reference(u, c["spec"]["cut"])
    v = f(t).tolist()
    jac = torch.autograd.functional.jacobian(f, t)
    formula = [float(bench.scaled(x, y)) for x, y in [(v, archived["target"]), (jac.tolist(), archived["rates"])]]
    ranks = [int(torch.linalg.matrix_rank(x)) for x in [jac[:4], jac]]
    results = dict(id=c["id"], formula=formula, ranks=ranks, mesh=[])
    for n in (48, 128):
        r = bench.solidgrad_run(c, p, t, t.new_tensor(bench.weight(c)), True, folder, n)
        r.pop("us", None)
        results["mesh"].append(bench.score(c, r))
    occt = external(p.capture(t, circle_segments=48), Path(folder)/"shape.step")
    for item in occt:
        item["error"] = float(bench.scaled(item["m"], v[4:]))
    results["occt"] = occt
    return results


if __name__ == "__main__":
    cases = [c for c in bench.cases() if c["family"] == "inertia"]
    with TemporaryDirectory() as folder:
        for c, a in zip(cases, bench.read("inertia136"), strict=True):
            try:
                result = run(c, a, folder)
            except Exception as e:
                result = dict(id=c["id"], failure=repr(e)[:360])
            print(json.dumps(result, allow_nan=False), flush=True)
