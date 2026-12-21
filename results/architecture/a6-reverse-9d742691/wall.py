"""Repeat both construction orders at the original wall clearances."""
import json
import sys
from pathlib import Path

from validation.adocct import bench
import solidgrad as sg
import torch

folder = Path("../solidgrad-benchmarks/results/architecture")
sys.path.extend(str(folder/name) for name in ("a5-order-f266e8be","a6-inertia-d0023465"))
from formula import reference
from wall_order import place_sketch


def measure(case, order):
    row = dict(id=case["id"], order=order, gap=case["gap"], split=case["spec"]["split"])
    p = place_sketch(case["spec"]) if order=="sketch" else bench.program(case)[0]
    t = p.initial_theta(dtype=torch.float64)
    assert t.tolist()==case["theta"]
    try:
        h = p.capture(t, circle_segments=48)
        row["built"] = True
        row["inertia"] = h.plate_inertia()
        row["jac"] = [list(r) for r in zip(*(h.plate_inertia_pullback(w) for w in torch.eye(6).tolist()), strict=True)]
    except sg.SolidGradError as exc:
        row.update(error=type(exc).__name__, reason=str(exc))
    else:
        if case["gap"] > 0.0:
            def y(u):
                return reference(u, True)[4:]
            row["value_error"] = float(bench.scaled(row["inertia"],y(t).tolist()))
            row["rate_error"] = float(bench.scaled(row["jac"],torch.autograd.functional.jacobian(y,t).T.tolist()))
    return row


for c in bench.cases():
    if c["family"]=="wall":
        for order in ("tool", "sketch"):
            print(json.dumps(measure(c,order),allow_nan=False),flush=True)
