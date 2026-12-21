"""Regenerate the A6 development summary from the three measurements."""
import json
import math
from pathlib import Path
from statistics import median


root = Path(__file__).parent


def read(name, n):
    rows = [json.loads(line) for line in (root / (name+".jsonl")).read_text().splitlines()]
    assert len(rows) == n
    return rows


def stats(values, tol=1e-8):
    v = list(values)
    assert v and all(math.isfinite(x) for x in v)
    return dict(n=len(v), median=median(v), maximum=max(v), within=sum(x < tol for x in v), limit=tol)


def analyze():
    original = read("baseline",208)
    new = read("measure",832)
    checks = read("checks",252)
    assert all(r["formula"] == [0.,0.] and r["ranks"] == [2,4] for r in original)
    ids = {r["id"] for r in original}
    assert len(ids) == 208 and len(new) == len(ids)*4
    assert set((r["id"],r["reuse"],r["n"]) for r in new) == {
        (k,reuse,n) for k in ids for reuse in (False,True) for n in (48,128)}
    mesh, timing = {}, {}
    for i,n in enumerate((48,128)):
        mesh[n] = {k:stats(r["mesh"][i]["errors"][k] for r in original)
                   for k in ("values","jac","vjp")}
        for retained in (False,True):
            cases = [r for r in new if r["n"]==n and r["reuse"]==retained]
            timing[f"{n}_{retained}"] = [median(r["microseconds"][i] for r in cases) for i in range(3)]
    recorded = {}
    for row in new:
        raw = [row[k] for k in ("values","jac","grad")]
        assert recorded.setdefault(row["id"],raw) == raw
    continuous = {k:stats(r["errors"][k] for r in new) for k in ("values","jac","grad","adjoint")}
    assert all(m["within"]==832 for m in continuous.values())
    principal = min(r["minimum"] for r in new)
    assert principal > 0.
    def occt(rows):
        return [stats(r["occt"][i]["error"] for r in rows) for i in range(3)]
    tapered = [r for r in checks if "slope" in r]
    edits = [r for r in checks if "differences" in r]
    assert len(tapered) == 16 and {r["id"] for r in edits} == ids
    fd = {}
    for index,step in enumerate((1e-3,1e-4,1e-5)):
        values = [r["differences"][index] for r in edits]
        assert all(r["step"]==step for r in values)
        fd[step] = dict(**stats((r["error"] for r in values),1e-6),
                        worst=max(values,key=lambda r:r["error"]))
    fits = [r for r in checks if "fit" in r]
    assert len(fits)==16
    for r in fits:
        last = r["fit"][-1]
        assert last["rank"] == (4 if r["use_tensor"] else 2)
        assert last["residual"] < 1e-11
        target = [1.3,5.7,25.+180*r["half"],.32]
        assert (max(abs(a-b) for a,b in zip(last["x"],target)) < 1e-8) == r["use_tensor"]
    far = [r for r in checks if "shift" in r]
    assert len(far)==12
    assert [r["shift"] for r in far if "failure" in r] == [1e8,1e8]
    return dict(observations=continuous,minimum_principal=principal,mesh=mesh,
                median_us=timing,occt=occt(original),taper_occt=occt(tapered),
                differences=fd,offsets=far,fits=len(fits))


if __name__ == "__main__":
    print(json.dumps(analyze(),allow_nan=False,indent=2))
