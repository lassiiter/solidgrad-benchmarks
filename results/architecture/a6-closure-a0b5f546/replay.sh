# Invoke from a disposable SolidGrad checkout. Retain the ignored directory across revisions.
set -eu
t=target/review/a6-closure
g=target/review/a6-closure-reg
b=../solidgrad-benchmarks/results/architecture
e=$b/a6-strips-0f596bdf
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case $1 in
 base)
    bash "$t/regress.sh" setup
    cp "$e/scale.py" "$t/"
    gzip -dc "$e/input.jsonl.gz" >"$t/input.jsonl"
    maturin develop --release --locked --uv
    python -B "$t/scale.py" >"$t/before.jsonl"
    cmp <(gzip -dc "$e/verified-scale.jsonl.gz") "$t/before.jsonl"
    python -B "$t/design.py" >"$t/programs.jsonl"
    python -B "$t/subset.py" >"$t/cost.jsonl"
    python -B "$t/reference.py" >"$t/control.jsonl"
    bash "$t/example.sh" inspect inspect
    "$t/inspect" <"$t/programs.jsonl" >"$t/base-native.jsonl"
    python -B "$t/screen.py" base >"$t/base.jsonl"
    python -B "$t/diagnose.py" >"$t/check-step.log"
    for f in precision frame surface area; do python -B "$t/$f.py" >"$t/$f.jsonl";done
    bash "$t/regress.sh" costbuild
    for f in heap time; do cp "target/release/examples/wall_$f" "$t/base-$f";done
    mkdir -p target/review/a6-preserve/checks
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" target/review/a6-preserve/checks/new-time
    ;;
 after)
    bash "$t/example.sh" inspect inspected
    "$t/inspected" <"$t/programs.jsonl" >"$t/after-native.jsonl"
    bash "$t/build.sh"
    (unset RAYON_NUM_THREADS; cargo test --release --locked --offline --no-fail-fast)
    bash "$t/regress.sh" rust
    bash "$t/regress.sh" strips
    bash "$t/regress.sh" python
    bash "$t/wheel.sh"
    bash "$t/regress.sh" costbuild
    for f in heap time;do cp "target/release/examples/wall_$f" "$t/after-$f";done
    bash "$t/prep.sh"
    bash "$t/timing.sh"
    bash "$t/costpair.sh"
    python "$t/audit.py" >"$t/summary.json"
    ;;
esac
