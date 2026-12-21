"""Reduce the pinned architecture acceptance run. See manifest for commands."""
import hashlib
import json
import math
import re
from pathlib import Path
from statistics import median

root = Path(__file__).parent
archive = Path("../solidgrad-benchmarks/results/architecture")
prior = archive / "a5-order-f266e8be"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def distribution(values):
    values = list(values)
    assert values and all(math.isfinite(x) for x in values)
    return dict(count=len(values), median=median(values), maximum=max(values))


def measurements():
    rust = (root / "families.log").read_text() + (root / "m13.log").read_text()

    def rows(name, n):
        records = re.findall(r"(?:^| )" + name + r",([^\n]+)", rust, re.M)
        assert len(records) == n, (name, len(records), n)
        return [row.split(",") for row in records]

    def errors(data, column):
        return distribution(float(r[column]) for r in data if r[column])

    loads = rows("fillet_load", 9)
    assert {(int(r[0]), int(r[3])) for r in loads} == {
        (c, w) for c in (12, 24, 48) for w in (-1, 0, 1)
    }
    for r in loads:
        for value in r[4:]:
            assert abs(float(value) - float(r[3])) < 1e-10
    motion = rows("motion", 244)
    assert all(r[-1] == "0" for r in motion)
    grid = rows("capture", 9)
    mesh = rows("mesh", 24)
    sweep = rows("sweep", 57)
    moments = rows("moments", 57)
    for group in (sweep, moments):
        assert [r[:2] for r in group if not r[-1]] == [["14", "0.0001"]]
    edits = rows("replay", 240)
    narrow = rows("narrow_replay", 16)
    closed = rows("closure", 56)
    assert all(r[6:] == ["0"] * 4 for r in closed)
    ranks = rows("rank", 21)
    orders = rows("box_order", 132)
    drills = rows("plate_order", 54)
    for data, name in [(orders, "box"), (drills, "plate")]:
        assert data == [r.split(",") for r in (prior / (name + ".csv")).read_text().splitlines()[1:]]
    return dict(
        fillet_load_columns=["circle", "height", "vertices", "expected", "checked", "projected"],
        fillet_load_rows=[list(map(float, r)) for r in loads],
        fillet_adjoint=errors(motion, 8),
        fillet_central_loss=errors(motion, 10),
        fillet_replay=errors(edits, 5),
        fillet_additional_generic_replay_successes=sum(int(r[-1]) for r in edits),
        fillet_narrow_velocity=errors(narrow, 5),
        fillet_closed_meshes=len(closed),
        fillet_rank_cases=sum(int(r[1]) for r in ranks),
        plate_moment_formula=errors(grid, 6),
        plate_value_remesh=errors(grid, 7),
        plate_rate_remesh=errors(grid, 8),
        plate_joint_adjoint=errors(mesh, 12),
        plate_joint_central_loss=errors(mesh, 15),
        plate_sample_velocities=sum(sum(map(int, r[6:9])) for r in mesh),
        plate_sweep_adjoint=errors(sweep, 3),
        plate_sweep_joint=errors(sweep, 5),
        plate_sweep_continuous=errors(moments, 4),
        plate_sweep_refused=[14, 0.0001],
        box_orders=len(orders), plate_orders=len(drills),
        plate_changed_indices=sum(r[5] == "0" for r in drills),
    )


def budgets():
    # Independently reduce all A0 phases from the raw samples.
    baseline = read(archive / "a0-native-99004d31/native.json")
    current = {**read(root / "recorded.json"), **read(root / "fillet-trace.json")}
    expected = read(prior / "budgets.json")
    assert len(current) == 10 and current.keys() == expected["heap"].keys()
    summary = {}
    for name, case in current.items():
        samples = case["samples"]
        assert len(samples) == 3
        for sample in samples:
            assert sample["after_drop_bytes"] == 0
            assert sample["reverse_visits"] == sample["capture"]["work"]["built_nodes"]
            for phase in ("first", "cached", "joint"):
                if phase == "joint" and name == "fillet_all":
                    assert sample[phase] is None
                    continue
                work = sample[phase]["work"]
                assert all(work[k] == 0 for k in (
                    "built_nodes", "full_builds", "local_probes", "output_probes",
                    "surface_comparisons", "seed_nodes", "moment_columns",
                ))
                assert work.get("fillet_wall_tests", 0) == 0
                assert work["checked_rows"] == (120 if name == "fillet_all" else 0)

        def heap(data):
            values = data["samples"]
            peaks = [max(x["peak_bytes"] for x in r.values() if isinstance(x, dict)) for r in values]
            return [median(r[p]["live_bytes"] for r in values) for p in ("capture", "first")] + [median(peaks)]

        old, new = heap(baseline[name]), heap(case)
        assert [old, new] == expected["heap"][name]
        assert all(b <= a * 1.25 + 16384 for a, b in zip(old, new))
        summary[name] = dict(visits=samples[0]["reverse_visits"], peak_bytes=[old[-1], new[-1]])
    for run in ("times", "repeat"):
        raw = read(prior / (run + ".json"))
        assert raw.keys() == current.keys()
        for name, result in raw.items():
            assert result["max_scaled_error"] <= 1e-10
            pairs = result["pairs"]
            assert len(pairs) == 3
            for i in range(4 if name == "fillet_all" else 5):
                values = []
                for side in ("capture", "recorded"):
                    assert all(len(pair[side]) == 15 for pair in pairs)
                    values.append(median(median(r[i] for r in p[side]) for p in pairs))
                assert values == expected["timing"][run]["ms"][name][i]
                assert 0 < values[1] <= 1.25 * values[0] + 0.05
                if i == 2:
                    summary[name][run + "_first_ms"] = values
    return summary


if __name__ == "__main__":
    reference = read(prior / "manifest.json")
    for k in ["compat.json", "history.jsonl", "fillet.jsonl", "wall-after.jsonl",
              "native-final.json", "recorded.json", "fillet-trace.json"]:
        assert sha(root / k) == reference["sha256"][k], k
    for k in ("input.json", "times.json", "repeat.json", "budgets.json"):
        assert sha(prior / k) == reference["sha256"][k]
    checks = read(root / "ordinary.json")["checks"]
    print(json.dumps(dict(measurements=measurements(), costs=budgets(), checks=checks),
                     indent=2, allow_nan=False))
