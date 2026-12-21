set -eu
h=target/review/a6-strips
b=../solidgrad-benchmarks/results/architecture
a=$b/a6-mixed-afae0450
u=$b/a6-support-f9581d7a
cp "$a/"{cost.py,trace.rs,oracle.py} "$h/"
for f in cost run-cost example; do sed 's/a6-mixed/a6-strips/g; s/a6_mixed/a6_strips/g' "$a/$f.sh" >"$h/$f.sh"; done
python -B "$h/inputs.py" >"$h/input.jsonl"
