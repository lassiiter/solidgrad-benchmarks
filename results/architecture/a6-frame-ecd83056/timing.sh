set -eu
s=target/review/a6-inertia-frame-reg
d=$s/checks
b=../solidgrad-benchmarks/results/architecture
o=$b/a5-order-f266e8be
cmp "$d/recorded.json" "$b/a6-notch-8386d5c2/recorded.json"
cmp "$d/fillet-trace.json" "$b/a6-notch-8386d5c2/fillet-trace.json"
cp "$o/budget.py" "$d/"
for f in times repeat; do target/release/examples/mesh_cost <"$o/input.json" >"$d/$f.json"; done
python "$d/budget.py" times repeat
python "$d/paired.py"
python "$s/replay_cost.py" >"$s/replay-cost.json"
python - "$s" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]+'/replay-cost.json'))
a=json.load(open(sys.argv[1]+'/checks/budgets.json'))
print(r['failed'],[v['failed'] for v in a['timing'].values()])
assert not r['failed'] and not any(v['failed'] for v in a['timing'].values())
PY
