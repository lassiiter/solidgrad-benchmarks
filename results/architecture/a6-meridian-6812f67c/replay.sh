set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-meridian
g=target/review/a6-meridian-reg
b=../solidgrad-benchmarks/results/architecture
p=target/review/a6-volume-reg/checks
case "$1" in
 base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    gzip -dc "$b/a6-volume-fa2556c5/extra-new.jsonl.gz" >"$d/extra-new.jsonl"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    mkdir -p "$p"
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" "$p/new-time"
    bash "$d/example.sh" joins joins
    python "$d/compare.py" | "$d/joins" >"$d/joins.jsonl"
    bash "$d/example.sh" read reader
    PYTHONPATH="$d/baseline:." python "$d/split_rate.py" >"$d/pre-split.jsonl"
    for key in analytic pose;do PYTHONPATH="$d/baseline:." python "$d/analytic.py" "$key" >"$d/$key-old.jsonl";done
    ;;
 after)
    bash "$d/release.sh"
    for key in analytic pose;do python "$d/analytic.py" "$key" >"$d/$key-new.jsonl";done
    for k in split_rate rates extra reverse;do python "$d/$k.py" >"$d/$k.jsonl";done
    bash "$d/verify.sh"
    bash "$d/strips.sh"
    python "$d/regression.py" >"$d/regression.json"
    bash "$d/step.sh"
    python "$d/axes.py" >"$d/axes-new.jsonl"
    bash "$d/round.sh" "$d/reader"
    python "$d/inspect_arc.py" flux >"$d/closure.jsonl"
    python "$d/bench.py" "$d/baseline" >"$d/bench.jsonl"
    bash "$d/timing.sh"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
