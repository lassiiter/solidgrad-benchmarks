set -eu
b=../solidgrad-benchmarks/results/architecture
d=target/review/a6-local
l=$b/a6-closure-a0b5f546
z=$b/a6-frame-ecd83056
for f in programs control after-native;do gzip -dc "$l/$f.jsonl.gz" >"$d/$f.jsonl";done
gzip -dc "$b/a6-strips-0f596bdf/input.jsonl.gz" >"$d/input.jsonl"
h=$b/a6-stations-d25265e2
gzip -dc "$h/after.jsonl.gz" >"$d/before.jsonl"
gzip -dc "$h/before.jsonl.gz" >"$d/pre-stations.jsonl"
cp "$z/"{design.py,placed.py,screen.py,neighborhood.py,edges.py} "$d/"
sed 's/a6-inertia-frame/a6-local/g;s/a6_frame/a6_local/g' "$z/example.sh" >"$d/example.sh"
cp "$h/"{export_cost.py,sample.py,rotations.py,local.py} "$d/"
python "$d/local.py" >"$d/local.jsonl"
