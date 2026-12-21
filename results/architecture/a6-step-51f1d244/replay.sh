# In an isolated SolidGrad checkout with its validation dependencies installed.
set -eu
p=target/review/a6-step
g=target/review/a6-step-reg
b=../solidgrad-benchmarks/results/architecture
l=$b/a6-closure-a0b5f546
e=$b/a6-strips-0f596bdf
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$1" in
 base)
    bash "$p/regress.sh" setup
    gzip -dc "$e/input.jsonl.gz" >"$p/input.jsonl"
    for f in programs after-native control; do gzip -dc "$l/$f.jsonl.gz" >"$p/$f.jsonl"; done
    cp "$p/after-native.jsonl" "$p/base-native.jsonl"
    maturin build --locked --release --offline --out "$p/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$p/baseline" "$p"/base-wheel/*.whl
    PYTHONPATH="$p/baseline:." python "$p/screen.py" base >"$p/base.jsonl"
    cmp "$p/base.jsonl" <(gzip -dc "$l/after.jsonl.gz")
    PYTHONPATH="$p/baseline:." python "$p/edges.py" >"$p/before-edges.jsonl"
    mkdir -p target/review/a6-closure-reg/checks
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" target/review/a6-closure-reg/checks/new-time
    ;;
 after)
    bash "$p/final.sh"
    bash "$p/native.sh"
    python "$p/screen.py" after >"$p/after.jsonl"
    python "$p/edges.py" >"$p/after-edges.jsonl"
    python "$p/properties.py" >"$p/analysis.jsonl"
    bash "$p/verify.sh"
    bash "$p/timing.sh"
    bash "$p/cost.sh" "$p/baseline"
    python "$p/audit.py"
    ;;
esac
