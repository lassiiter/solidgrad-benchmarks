set -eu
t=target/review/a6-tilted-spin
d=target/review/a6-tilted-spin-reg/checks
o=../solidgrad-benchmarks/results/architecture/a5-order-f266e8be
cp "$d/budgets.json" "$t/initial-budgets.json"
for f in times repeat; do
    cp "$d/$f.json" "$t/initial-$f.json"
    taskset -c 2 target/release/examples/mesh_cost <"$o/input.json" >"$d/$f.json"
done
python "$d/budget.py" times repeat
python - "$d" <<'PY'
import json,sys
assert not any(x['failed'] for x in json.load(open(sys.argv[1]+'/budgets.json'))['timing'].values())
PY
