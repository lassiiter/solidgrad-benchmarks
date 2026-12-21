set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-arcs
g=target/review/a6-arcs-reg
b=../solidgrad-benchmarks/results/architecture
p=target/review/a6-cap-frames-reg/checks
case "$1" in
 base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    python "$d/timing-input.py"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    bash "$d/example.sh" surfaces surfaces
    for file in local programs;do "$d/surfaces" <"$d/$file.jsonl" >"$d/$file-surfaces.jsonl";done
    bash "$d/example.sh" read prior-reader
    mkdir -p "$p"
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" "$p/new-time"
    ;;
 after)
    bash "$d/release.sh"
    python -m pytest -q tests/integration/test_short_step_rims.py
    bash "$d/verify.sh"
    bash "$d/strips.sh"
    python "$d/regression.py" >"$d/regression.json"
    bash "$d/step.sh"
    python "$d/axes.py" >"$d/axes-new.jsonl"
    cmp "$d/edges.jsonl" <(gzip -dc "$b/a6-frame-ecd83056/after-edges.jsonl.gz")
    cmp "$d/tilt.jsonl" <(gzip -dc "$b/a6-tilt-4b954a88/new.jsonl.gz")
    cmp "$d/boundary.jsonl" <(gzip -dc "$b/a6-tilt-4b954a88/boundary-new.jsonl.gz")
    bash "$d/inspect.sh" "$d/baseline" "$d/prior-reader"
    bash "$d/round.sh" "$d/prior-reader"
    bash "$d/recheck.sh" "$d/baseline"
    PYTHONPATH="$d/baseline:." python "$d/planes.py" >"$d/planes-old.jsonl"
    python "$d/planes.py" >"$d/planes-new.jsonl"
    python "$d/randomized.py" "$d/baseline" >"$d/randomized.jsonl"
    python "$d/split.py" >"$d/split.jsonl"
    bash "$d/second.sh" "$d/baseline" >"$d/second.jsonl"
    python "$d/paired_export.py" "$d/baseline" >"$d/paired-export.jsonl"
    bash "$d/timing.sh"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
