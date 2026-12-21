"""Fresh and retained continuous measurements on the A6 slot inputs."""
from validation.adocct import bench
import torch
import numpy as np
from time import perf_counter_ns as clock
import json


def measure(c, n, reuse):
    p, t = bench.program(c)
    w = t.new_tensor([.3, -.7, .4, -.2, .8, -.5])
    cap = p.capture(t, circle_segments=n) if reuse else None
    start = clock()
    y = p.plate_inertia(t, circle_segments=n, pre_captured=cap, shared_reverse=True)
    middle = clock()
    grad, = torch.autograd.grad(w @ y, t, retain_graph=True)
    end = clock()
    jac = torch.stack([torch.autograd.grad(z, t, retain_graph=True)[0] for z in y])
    cached = clock()
    jac_ref = np.asarray(c["jac"])
    value = y.detach().tolist()
    m = np.array([[value[0], value[3], value[4]], [value[3], value[1], value[5]],
                  [value[4], value[5], value[2]]])
    row = dict(id=c["id"], n=n, reuse=reuse, values=value, jac=jac.tolist(), grad=grad.tolist(),
               minimum=float(np.linalg.eigvalsh(m).min()), microseconds=[(middle-start)/1e3,
               (end-middle)/1e3, (cached-end)/1e3])
    err = bench.scaled
    row["errors"] = dict(values=err(value,c["values"]), jac=err(row["jac"], jac_ref),
                         grad=err(row["grad"], w.tolist() @ jac_ref),
                         adjoint=err(row["grad"], (w @ jac).tolist()))
    if reuse:
        row["errors"]["columns"] = err(row["jac"], np.asarray(cap.plate_inertia_jacobian()).T)
    return row


if __name__ == "__main__":
    for c in bench.cases():
        if c["family"] == "inertia":
            for n in (48, 128):
                for reuse in (False, True):
                    try:
                        row = measure(c, n, reuse)
                    except Exception as e:
                        row = dict(id=c["id"], n=n, reuse=reuse, failure=repr(e)[:300])
                    print(json.dumps(row, allow_nan=False), flush=True)
