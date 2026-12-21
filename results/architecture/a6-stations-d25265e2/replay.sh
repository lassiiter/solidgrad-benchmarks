# Start from a dedicated SolidGrad checkout with the validation environment installed.
set -eu
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-stations
g=target/review/a6-stations-reg
b=../solidgrad-benchmarks/results/architecture
z=$b/a6-frame-ecd83056
t=$b/a6-tilt-4b954a88
case "$1" in
 base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    gzip -dc "$z/neighbor-new.jsonl.gz" >"$d/neighbor-new.jsonl"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    python "$d/local.py" >"$d/local.jsonl"
    bash "$d/example.sh" caps caps
    "$d/caps" <"$d/local.jsonl" >"$d/local-caps.jsonl"
    "$d/caps" <"$d/programs.jsonl" >"$d/caps.jsonl"
    cmp "$d/caps.jsonl" <(gzip -dc "$z/caps.jsonl.gz")
    python "$d/stations.py" >"$d/stations.jsonl"
    (
        export PYTHONPATH="$d/baseline:."
        for f in frames candidates ablate;do python "$d/$f.py" >"$d/$f.jsonl";done
        python "$d/quick.py" >"$d/quick-old.jsonl"
        python "$d/sample.py" >"$d/sample-old.jsonl"
        python "$d/rotations.py" >"$d/rotation-old.jsonl"
    )
    mkdir -p target/review/a6-tilt-reg/checks
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" target/review/a6-tilt-reg/checks/new-time
    ;;
 after)
    maturin develop --release --locked --uv
    bash "$d/release.sh"
    python -m pytest -q tests/integration/test_short_step_rims.py
    python "$d/quick.py" >"$d/quick-new.jsonl"
    python "$d/sample.py" >"$d/sample-new.jsonl"
    python "$d/rotations.py" >"$d/rotation-new.jsonl"
    python "$d/chart.py" >"$d/chart.jsonl"
    bash "$d/step.sh"
    PYTHONPATH="$d/baseline:." python "$d/supports.py" >"$d/supports-old.jsonl"
    python "$d/supports.py" >"$d/supports-new.jsonl"
    cmp "$d/edges.jsonl" <(gzip -dc "$z/after-edges.jsonl.gz")
    cmp "$d/tilt.jsonl" <(gzip -dc "$t/new.jsonl.gz")
    cmp "$d/boundary.jsonl" <(gzip -dc "$t/boundary-new.jsonl.gz")
    bash "$d/verify.sh"
    bash "$d/strips.sh"
    python "$d/regression.py" >"$d/regression.json"
    cmp "$d/regression.json" "$z/regression.json"
    bash "$d/timing.sh"
    bash "$d/cost.sh" "$d/baseline"
    bash "$d/repeat.sh" "$d/baseline"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
