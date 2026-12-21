"""Run from the kernel root with PYTHONPATH=. and the historical inputs."""
import json
import math
import tempfile

from validation.adocct import bench
import solidgrad as sg
import torch


def place_sketch(spec):
    m = sg.Model()
    r = m.param("radius", spec["q"][0])
    a = m.param("span", spec["q"][1]) / 2.
    angle = m.param("angle", spec["angle"]) * (math.pi / 180.)
    x = 10. + m.param("shift", spec["shift"])
    c, s = sg.cos(angle), sg.sin(angle)

    def point(u, v):
        return (x + c*u - s*v, 7.5 + s*u + c*v)

    path = m.sketch().move_to(*point(-a, -r)).line_to(*point(a, -r))
    if spec["split"]:
        path.arc_to(*point(a+r, 0.), center=point(a, 0.))
    path.arc_to(*point(a, r), center=point(a, 0.)).line_to(*point(-a, r))
    if spec["split"]:
        path.arc_to(*point(-a-r, 0.), center=point(-a, 0.))
    path.arc_to(*point(-a, -r), center=point(-a, 0.))
    return m.compile(m.cube(20., 15., 10.) - path.extrude(12.).translate(0., 0., -1.))


def run(case, order, folder):
    row = dict(id=case["id"], gap=case["gap"], order=order, theta=case["theta"],
               split=case["spec"]["split"])
    if order == "sketch":
        p = place_sketch(case["spec"])
        t = p.initial_theta(dtype=torch.float64)
    else:
        p, t = bench.program(case)
    assert t.tolist() == case["theta"]
    w = t.new_tensor(bench.weight(case))
    try:
        result = bench.solidgrad_run(case, p, t, w, True, folder)
    except sg.SolidGradError as e:
        row.update(error=type(e).__name__, reason=str(e))
    else:
        result.pop("us")
        row.update(bench.score(case, result))
    return row


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        for case in bench.cases():
            if case["family"] == "wall":
                for order in ("tool", "sketch"):
                    print(json.dumps(run(case, order, folder), allow_nan=False), flush=True)
