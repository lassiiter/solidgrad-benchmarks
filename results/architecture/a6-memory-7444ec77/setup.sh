set -eu
d=target/review/a6-memory
b=../solidgrad-benchmarks/results/architecture
r=$b/a6-replay-dacdaf15
j=$b/a6-junction-c86a9091
gzip -dc "$j/input.jsonl.gz" >"$d/input.jsonl"
cp "$j/switch.py" "$r/"{inputs.py,probe.rs,cost.py,adjacent.py,motion.py,steps.py,midpoint.py,neighbor_probe.py} "$d/"
python "$d/inputs.py" >"$d/edits.jsonl"
python "$d/cost.py"
for f in check confirm regress budget; do
   sed 's@target/review/a6-replay@target/review/a6-memory@g; /^for mode in heap time;/d' "$r/$f.sh" >"$d/$f.sh"
done
