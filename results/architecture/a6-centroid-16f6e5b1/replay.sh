set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-centroid
g=target/review/a6-centroid-reg
p=target/review/a6-stock-reg/checks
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
    PYTHONPATH="$d/baseline:." python -B ../solidgrad-benchmarks/results/architecture/a6-reserved-9d742691/confirm.py >"$d/parent-confirmation.jsonl"
    PYTHONPATH="$d/baseline:." python "$d/reverse.py" >"$d/original.jsonl"
    ;;
after)
    bash "$d/release.sh"
    bash "$d/verify.sh"
    bash "$d/strips.sh"
    python "$d/regression.py" >"$d/regression.json"
    bash "$d/geometry.sh" "$d/reader"
    python "$d/study.py" >"$d/study.jsonl"
    python "$d/refusal.py" >"$d/refusal.jsonl"
    python "$d/costs.py" heap >"$d/memory-input.jsonl"
    bash "$d/example.sh" memory memory
    "$d/memory" <"$d/memory-input.jsonl" >"$d/memory.jsonl"
    bash "$d/example.sh" arms arms
    python "$d/compare.py" | "$d/arms" >"$d/arms.jsonl"
    PYTHONPATH="$d/baseline:." python "$d/shift.py" >"$d/shift-old.jsonl"
    python "$d/shift.py" >"$d/shift-new.jsonl"
    python "$d/mesh.py" >"$d/mesh.jsonl"
    python "$d/paired.py" "$d/baseline" >"$d/costs.jsonl"
    bash "$d/timing.sh"
    python "$d/audit.py" >"$d/summary.json"
    ;;
esac
