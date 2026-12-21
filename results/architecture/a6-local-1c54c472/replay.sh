set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-local
g=target/review/a6-local-reg
b=../solidgrad-benchmarks/results/architecture
h=$b/a6-stations-d25265e2
z=$b/a6-frame-ecd83056
t=$b/a6-tilt-4b954a88
case "$1" in
 base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    bash "$d/example.sh" read old-read
    PYTHONPATH="$d/baseline:." python "$d/inputs.py" | "$d/old-read" >"$d/old.jsonl"
    mkdir -p target/review/a6-stations-reg/checks
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" target/review/a6-stations-reg/checks/new-time
    ;;
 after)
    bash "$d/example.sh" read new-read
    bash "$d/release.sh"
    python "$d/inputs.py" | "$d/new-read" >"$d/new.jsonl"
    python "$d/oriented.py" emit | "$d/new-read" >"$d/oriented-read.jsonl"
    for f in placements oriented integrate; do
        name=$f
        if test "$f" = integrate; then name=caps; fi
        python "$d/$f.py" >"$d/$name.jsonl"
    done
    bash "$d/step.sh"
    for f in after neighbor sample-new rotation-new supports-new; do cmp "$d/$f.jsonl" <(gzip -dc "$h/$f.jsonl.gz");done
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
