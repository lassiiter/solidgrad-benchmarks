set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-volume
g=target/review/a6-volume-reg
b=../solidgrad-benchmarks/results/architecture
p=target/review/a6-arcs-reg/checks
case "$1" in
 base)
    bash "$d/setup.sh"
    bash "$d/setup-reg.sh"
    cp "$d/after-native.jsonl" "$d/old-native.jsonl"
    cp "$b/a6-arcs-7144d700/inspect_arc.py" "$d/"
    maturin build --locked --release --offline --out "$d/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$d/baseline" "$d"/base-wheel/*.whl
    mkdir -p "$p"
    bash "$g/checks/build.sh" time old-time
    cp "$g/checks/old-time" "$p/new-time"
    bash "$d/probe.sh"
    python "$d/determinants.py" <"$d/trace.log" >"$d/decision.jsonl"
    PYTHONPATH="$d/baseline:." python "$d/extra.py" >"$d/extra-old.jsonl"
    ;;
 after)
    bash "$d/example.sh" inspect native
    bash "$d/example.sh" read reader
    "$d/native" <"$d/programs.jsonl" >"$d/after-native.jsonl"
    bash "$d/release.sh"
    bash "$d/verify.sh"
    bash "$d/strips.sh"
    python "$d/regression.py" >"$d/regression.json"
    bash "$d/step.sh"
    python "$d/axes.py" >"$d/axes-new.jsonl"
    bash "$d/round.sh" "$d/reader"
    python "$d/inspect_arc.py" flux >"$d/closure.jsonl"
    python "$d/rates.py" >"$d/probes.jsonl"
    python "$d/rates.py" emit | "$d/reader" >"$d/rates-read.jsonl"
    python "$d/extra.py" >"$d/extra-new.jsonl"
    python "$d/reverse.py" >"$d/reverse.jsonl"
    python "$d/split_rate.py" >"$d/split-rate.jsonl"
    python "$d/cost.py" "$d/baseline" >"$d/cost.jsonl"
    bash "$d/timing.sh"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
