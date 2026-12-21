# Run with bash at the kernel root in clean disposable sibling checkouts.
set -eu
d=target/review/a6-junction
b=../solidgrad-benchmarks/results/architecture
w=$b/a6-wall-955e49f1
v=$b/a6-notch-8386d5c2
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$1" in
  before|after)
    maturin develop --release --locked --uv
    python -B "$d/inputs.py" <"$v/junction.jsonl" >"$d/input.jsonl"
    cp "$v/native.rs" "$d/"
    bash "$d/rebuild.sh"
    if [ "$1" = before ]; then
        python -B "$v/junction.py" >"$d/baseline.jsonl"
        cmp "$d/baseline.jsonl" "$v/junction.jsonl"
        for i in heap time native; do mv "$d/$i.jsonl" "$d/before-$i.jsonl"; done
        exit
    fi
    mv "$d/time.jsonl" "$d/busy.jsonl"
    python -B "$v/junction.py" >"$d/after.jsonl"
    python -B "$w/control.py" <"$d/input.jsonl" >"$d/control.jsonl"
    python -B "$d/measure_junction.py" >"$d/results.jsonl"
    python -B "$d/adjacent.py" >"$d/adjacent.jsonl"
    python -B "$d/switch.py" >"$d/expanded.jsonl"
    python -B "$v/measure.py" >"$d/regression.jsonl"
    python -B "$v/neighbors.py" >"$d/neighbors.jsonl"
    gzip -dc "$w/input.jsonl.gz" >"$d/wall-input.jsonl"
    target/release/examples/a6_notch <"$d/wall-input.jsonl" >"$d/wall-native.jsonl"
    target/release/examples/wall_heap <"$d/wall-input.jsonl" >"$d/wall-heap.jsonl"
    cmp "$d/regression.jsonl" "$v/after.jsonl"
    cmp "$d/neighbors.jsonl" "$v/neighbors.jsonl"
    cmp "$d/wall-native.jsonl" "$v/native.jsonl"
    bash "$d/regress.sh"
    python -m pytest -q tests
    bash "$d/confirm.sh"
    ;;
  timing)
    o=$b/a5-order-f266e8be
    cp "$o/budget.py" "$d/"
    for f in times repeat third fourth; do target/release/examples/mesh_cost <"$o/input.json" >"$d/$f.json"; done
    python "$d/budget.py" times repeat third fourth
    target/release/examples/wall_time <"$d/input.jsonl" >"$d/time.jsonl"
    target/release/examples/wall_time <"$d/wall-input.jsonl" >"$d/wall-time.jsonl"
    python -B "$d/audit.py" >"$d/summary.json"
    ;;
  *) exit 1;;
esac
