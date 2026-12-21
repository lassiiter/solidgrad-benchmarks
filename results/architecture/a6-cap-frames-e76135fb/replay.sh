set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-cap-frames
g=target/review/a6-cap-frames-reg
b=../solidgrad-benchmarks/results/architecture
j=$b/a6-local-1c54c472
z=$b/a6-frame-ecd83056
t=$b/a6-tilt-4b954a88
case "$1" in
 base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    cargo test --release --locked --offline -p solidgrad-step --lib --no-run >"$d/root-build.log" 2>&1
    exe=$(sed -nE 's/.*Executable unittests .*\(([^)]+)\).*/\1/p' "$d/root-build.log")
    bash "$d/repeat-root.sh" "$exe" >"$d/root-old.txt"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    (
        export PYTHONPATH="$d/baseline:."
        for f in flux align signed axes diff;do
            name=$f
            if test "$f" = axes || test "$f" = diff; then name=$f-old;fi
            python "$d/$f.py" >"$d/$name.jsonl"
        done
    )
    mkdir -p target/review/a6-local-reg/checks
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" target/review/a6-local-reg/checks/new-time
    ;;
 after)
    python "$d/projection.py"
    bash "$d/release.sh"
    exe=$(sed -nE 's/.*Running unittests src.lib.rs .*\((target.release.build.solidgrad-step[^)]*)\).*/\1/p' "$d/release.log")
    bash "$d/repeat-root.sh" "$exe" >"$d/root-new.txt"
    python "$d/links_uv.py" >"$d/links_uv.jsonl"
    python -m pytest -q tests/integration/test_short_step_rims.py
    for f in flux axes diff;do python "$d/$f.py" >"$d/$f-new.jsonl";done
    bash "$d/step.sh"
    bash "$d/round.sh"
    for f in supports-new rotation-new new oriented oriented-read;do cmp "$d/$f.jsonl" <(gzip -dc "$j/$f.jsonl.gz");done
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
    python "$d/paired_export.py" "$d/baseline" >"$d/paired-export.jsonl"
    bash "$d/second.sh" "$d/baseline" >"$d/second.jsonl"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
