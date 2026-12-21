"""A6 fresh differences, remote origins, nonuniform profiles and local fits."""
import json
import itertools
from pathlib import Path
from tempfile import TemporaryDirectory

from validation.adocct import bench
from tests.geometry.test_slot_moments import profile
from baseline import external
from formula import reference
import torch


def reverse(h):
    return list(zip(*(h.plate_inertia_pullback(w) for w in torch.eye(6).tolist()),strict=True))


def emit(**kw):
    print(json.dumps(kw, allow_nan=False), flush=True)


def error(x, y):
    return float(bench.scaled(x.detach().tolist(), y.detach().tolist()))


def differences(c):
    p, t = bench.program(c)
    t = t.detach()
    jac = t.new_tensor(reverse(p.capture(t, circle_segments=48))).T
    edits = []
    for step in [1e-3, 1e-4, 1e-5]:
        rows = []
        signs = []
        for dt in torch.eye(4, dtype=t.dtype)*step:
            a, b = [p.plate_inertia(t + sign*dt, circle_segments=48) for sign in (1, -1)]
            signs.append((a,b))
            rows.append((a-b)/(2*step))
        fd = torch.stack(rows).T
        i,k = divmod(int(((fd-jac).abs()/jac.abs().clamp_min(1.)).argmax()),4)
        edits.append(dict(step=step, error=error(fd, jac), worst=[i,k],
                          jac=float(jac[i,k]), fd=float(fd[i,k]),
                          plus=float(signs[k][0][i]), minus=float(signs[k][1][i])))
    return dict(id=c["id"], differences=edits)


def fit(cut, split, use_tensor, half):
    s = dict(q=[1.3, 5.7], angle=25., shift=.32, cut=cut, split=split)
    p = bench.slot_plan(s, pose=True)
    target = p.initial_theta(dtype=torch.float64).detach()
    x = target.new_tensor([1.35, 5.5, 18.+180.*half, .22])
    goal = reference(target, cut)
    scale = goal.abs().clamp_min(1.)
    history = []
    for _ in range(10):
        h = p.capture(x, circle_segments=48)
        y = list(h.plate_moments())
        rows = [list(r) for r in h.plate_moments_jacobian()]
        if use_tensor:
            y.extend(h.plate_inertia())
            for r, z in zip(rows, reverse(h), strict=True):
                r.extend(z)
        jac = x.new_tensor(rows).T / scale[:len(y), None]
        residual = (x.new_tensor(y)-goal[:len(y)]) / scale[:len(y)]
        history.append(dict(x=x.tolist(), rank=int(torch.linalg.matrix_rank(jac, rtol=1e-10)),
                            residual=float(residual.abs().max())))
        if history[-1]["residual"] < 1e-11:
            break
        x = x - torch.linalg.pinv(jac, rtol=1e-10) @ residual
    return dict(fit=history, use_tensor=use_tensor, cut=cut, split=split, half=half)


if __name__ == "__main__":
    for flags in itertools.product([False, True], repeat=4):
        try:
            emit(**fit(*flags))
        except Exception as e:
            emit(flags=flags, failure=repr(e)[:300])
    for split in (False, True):
        p = bench.slot_plan(dict(q=[1.5,5.], split=split, angle=27., shift=0., cut=False), pose=True)
        for shift in (0., 1e3, 1e5, 1e6, 1e7, 1e8):
            t = torch.tensor([1.5,5.,27.,shift], dtype=torch.float64)
            try:
                h = p.capture(t, circle_segments=48)
                f = lambda u: reference(u, False)[4:]
                jac = torch.autograd.functional.jacobian(f,t)
                emit(split=split, shift=shift, value=error(t.new_tensor(h.plate_inertia()), f(t)),
                     jac=error(t.new_tensor(reverse(h)).T,jac))
            except Exception as e:
                emit(split=split, shift=shift, failure=repr(e)[:300])
    with TemporaryDirectory() as folder:
        for cut,split,slope,sketch in itertools.product([False,True], [False,True], [-.13,.12], [False,True]):
            try:
                p = profile(slope,split,cut,place_sketch=sketch)
                t = p.initial_theta(dtype=torch.float64).detach()
                h = p.capture(t,circle_segments=48)
                y = h.plate_inertia()
                occt = external(h, Path(folder)/"part.step")
                for r in occt:
                    r["error"] = float(bench.scaled(r["m"],y))
                emit(cut=cut,split=split,slope=slope,sketch=sketch,occt=occt,values=y)
            except Exception as e:
                emit(cut=cut,split=split,slope=slope,sketch=sketch,failure=repr(e)[:300])
    for c in bench.cases():
        if c["family"] == "inertia":
            try:
                emit(**differences(c))
            except Exception as e:
                emit(id=c["id"],failure=repr(e)[:300])
