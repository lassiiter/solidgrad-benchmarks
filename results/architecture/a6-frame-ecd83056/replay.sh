# Run in an isolated SolidGrad checkout with validation packages installed.
set -eu
p=target/review/a6-inertia-frame
g=target/review/a6-inertia-frame-reg
b=../solidgrad-benchmarks/results/architecture
l=$b/a6-closure-a0b5f546
e=$b/a6-strips-0f596bdf
o=$b/a6-step-51f1d244
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$1" in
 base)
    bash "$p/regress.sh" setup
    gzip -dc "$e/input.jsonl.gz" >"$p/input.jsonl"
    for f in programs after-native control; do gzip -dc "$l/$f.jsonl.gz" >"$p/$f.jsonl"; done
    gzip -dc "$o/after-edges.jsonl.gz" >"$p/before-edges.jsonl"
    maturin build --locked --release --offline --out "$p/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$p/baseline" "$p"/base-wheel/*.whl
    bash "$p/example.sh" caps caps
    "$p/caps" <"$p/programs.jsonl" >"$p/caps.jsonl"
    python "$p/section.py" >"$p/sections.jsonl"
    (
       export PYTHONPATH="$p/baseline:."
       python "$p/screen.py" after >"$p/before.jsonl"
       cmp "$p/before.jsonl" <(gzip -dc "$o/after.jsonl.gz")
       python "$p/stages.py" >"$p/stages-old.jsonl"
       python "$p/diagnose.py" >"$p/diag.jsonl"
       python "$p/neighborhood.py" >"$p/neighbor-old.jsonl"
       python "$p/seams.py" >"$p/seams-old.jsonl"
       python "$p/signed.py" >"$p/signed-old.jsonl"
    )
    mkdir -p target/review/a6-step-reg/checks
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" target/review/a6-step-reg/checks/new-time
    gzip -dc "$p/global.patch.gz" >"$p/global.patch"
    git apply "$p/global.patch"
    trap 'git apply -R "$p/global.patch"' EXIT
    maturin develop --release --locked --uv
    python "$p/signed.py" >"$p/signed-broad.jsonl"
    ;;
 after)
    bash "$p/final.sh"
    bash "$p/example.sh" caps rebuilt
    "$p/rebuilt" <"$p/programs.jsonl" >"$p/rebuilt.jsonl"
    cmp "$p/rebuilt.jsonl" "$p/caps.jsonl"
    bash "$p/check.sh"
    python "$p/signed.py" >"$p/signed-final.jsonl"
    bash "$p/verify.sh"
    bash "$p/regress.sh" strips
    python "$p/neighbors.py" "$g/small.jsonl"
    bash "$p/timing.sh"
    bash "$p/cost.sh" "$p/baseline"
    python "$p/regression.py" >"$p/regression.json"
    python "$p/audit.py" >"$p/summary.json"
    ;;
esac
