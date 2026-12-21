"""Reduce the A6 slot replay. Run in this archive beside its pinned siblings."""
from pathlib import Path
import json
from statistics import median


d = Path(__file__).resolve().parent
prior = d.parent / "a6-inertia-d0023465"


def read(path, size):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == size
    return rows


def compare():
    before, after = [read(d / f"{s}.jsonl", 216) for s in ("before", "after")]
    all_ids = set()
    groups = {}
    for a, b in zip(before, after, strict=True):
        assert all(a[k] == b[k] for k in ("tag", "cut", "split", "jac", "values", "v", "f"))
        assert b["tag"] not in all_ids
        all_ids.add(b["tag"])
        build = b["build"]["work"]
        assert build == a["build"]["work"] and build["full_builds"] == 1
        for phase in ("build","rate"):
            w = b[phase]["work"]
            assert not any(w[k] for k in ("local_probes","output_probes","surface_comparisons"))
        old, new = a["rate"]["work"].copy(), b["rate"]["work"].copy()
        searches = old.pop("surface_comparisons")
        transfers = new.pop("slot_transfers", 0)
        del new["surface_comparisons"]
        assert new == old and not new["full_builds"] and not new["built_nodes"]
        split, cut = b["split"], b["cut"]
        group = ("cut" if cut else "prism") + ("_split" if split else "_whole")
        assert searches == ((672 if split else 480) if cut else 0)
        assert transfers == ((48 if split else 40) if cut else 0)
        row = groups.setdefault(group, dict(n=0, old_searches=searches, transfers=transfers,
                                          live_delta=[], peak_delta=[]))
        row["n"] += 1
        row["live_delta"].append(b["build"]["live_bytes"] - a["build"]["live_bytes"])
        def peak(r):
            return max(r[k]["peak_bytes"] for k in ("build", "rate"))
        row["peak_delta"].append(peak(b)-peak(a))
    for key, row in groups.items():
        assert row["n"] == (56 if key.startswith("cut") else 52)
        for name in ("live_delta", "peak_delta"):
            values = row[name]
            row[name] = [min(values), median(values), max(values)]
    return groups, {b["tag"] for b in after if b["cut"]}


def replay(cuts):
    before = read(prior / "measure.jsonl", 832)
    after = read(d / "measure.jsonl", 832)
    times = {}
    for a, b in zip(before, after, strict=True):
        key = ("cut" if b["id"] in cuts else "prism") + f'_{b["n"]}_{b["reuse"]}'
        times.setdefault(key, []).append([a.pop("microseconds"), b.pop("microseconds")])
        assert a == b and max(b["errors"].values()) < 1e-8
    assert len(times)==8 and all(len(v)==104 for v in times.values())
    timing = {k:[[median(r[j][i] for r in rows) for i in range(3)] for j in (0,1)]
              for k,rows in sorted(times.items())}
    return dict(evaluations=len(after), median_us=timing, worst={
        k:max(row["errors"][k] for row in after) for k in after[0]["errors"]})


def wall():
    rows = read(d / "wall.jsonl",128)
    assert len({(r["id"],r["order"]) for r in rows}) == 128
    for row in rows:
        if row["gap"] <= 1e-8:
            assert row["error"]=="CadBuildError" and "built" not in row
        else:
            assert row["built"] and max(row["value_error"],row["rate_error"]) < 1e-8
    ok = [r for r in rows if r.get("built")]
    assert len(ok)==72
    return dict(accepted=len(ok),refused=len(rows)-len(ok),
                minimum_gap=min(r["gap"] for r in ok),
                values=max(r["value_error"] for r in ok),
                rates=max(r["rate_error"] for r in ok))


def architecture():
    budgets = json.loads((d / "budgets.json").read_text())
    assert len(budgets["heap"]) == 10
    for ref, new in budgets["heap"].values():
        assert all(b <= 1.25*a + 16384 for a,b in zip(ref,new,strict=True))
    results = {}
    for run, record in budgets["timing"].items():
        samples = json.loads((d / f"{run}.json").read_text())
        assert samples.keys()==budgets["heap"].keys()
        checks = []
        for name, sample in samples.items():
            assert sample["max_scaled_error"] < 1e-10
            pairs = sample["pairs"]
            assert len(pairs)==3
            for i in range(4 if name=="fillet_all" else 5):
                costs = []
                for side in ("capture","recorded"):
                    assert all(len(p[side]) == 15 for p in pairs)
                    costs.append(median(median(row[i] for row in p[side]) for p in pairs))
                assert costs==record["ms"][name][i]
                checks.append(costs[1] <= 1.25*costs[0]+0.05)
        assert len(checks)==49
        results[run]=dict(within=sum(checks),count=len(checks),failures=record["failed"])
    return results


if __name__ == "__main__":
    comparison, cuts = compare()
    print(json.dumps(dict(native=comparison, wall=wall(), python=replay(cuts),
                          architecture=architecture()), indent=2, allow_nan=False))
