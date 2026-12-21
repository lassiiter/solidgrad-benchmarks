set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-tilted-spin
g=target/review/a6-tilted-spin-reg
p=target/review/a6-tilted-mesh-reg/checks
case "$1" in
base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    python "$d/prepare.py"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    mkdir -p "$p"
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" "$p/new-time"
    bash "$d/example.sh" read reader
    PYTHONPATH="$d/baseline:." python "$d/paired.py" heap >"$d/rails-input.jsonl"
    bash "$d/example.sh" trace old-trace
    "$d/old-trace" <"$d/rails-input.jsonl" >"$d/before-trace.jsonl"
    for k in laws split layout;do PYTHONPATH="$d/baseline:." python "$d/$k.py" >"$d/$k-before.jsonl";done
    ;;
after)
    bash "$d/release.sh"
    bash "$d/verify.sh"
    bash "$d/strips.sh"
    python "$d/regression.py" >"$d/regression.json"
    bash "$d/geometry.sh" "$d/reader"
    python "$d/study.py" >"$d/study.jsonl"
    python "$d/refusal.py" >"$d/refusal.jsonl"
    python "$d/probes.py" >"$d/candidate.jsonl"
    python "$d/spin.py" >"$d/spin.jsonl"
    for k in laws split layout roundoff;do python "$d/$k.py" >"$d/$k.jsonl";done
    bash "$d/example.sh" trace new-trace
    "$d/new-trace" <"$d/rails-input.jsonl" >"$d/after-trace.jsonl"
    python "$d/shift.py" >"$d/shift-new.jsonl"
    python "$d/mesh.py" >"$d/mesh.jsonl"
    python "$d/seams.py" >"$d/seams.jsonl"
    python "$d/paired.py" "$d/baseline" >"$d/costs.jsonl"
    if ! bash "$d/timing.sh"; then
        python - "$g" <<'CHECK'
from pathlib import Path
import json,sys
g=Path(sys.argv[1])
assert not json.load(open(g/'replay-cost.json'))['failed']
v=json.load(open(g/'checks/budgets.json'))
assert any(q['failed'] for q in v['timing'].values())
print("Initial timing failure", {k:s['failed'] for k,s in v['timing'].items()})
CHECK
    fi
    bash "$d/pinned.sh"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
