set -eu
b=../solidgrad-benchmarks/results/architecture
d=target/review/a6-stations
l=$b/a6-closure-a0b5f546
z=$b/a6-frame-ecd83056
for f in programs control after-native;do gzip -dc "$l/$f.jsonl.gz" >"$d/$f.jsonl";done
gzip -dc "$b/a6-strips-0f596bdf/input.jsonl.gz" >"$d/input.jsonl"
gzip -dc "$z/after.jsonl.gz" >"$d/before.jsonl"
cp "$z/"{design.py,placed.py,caps.rs,section.py,screen.py,neighborhood.py,edges.py,stages.py,diagnose.py} "$d/"
sed 's/a6-inertia-frame/a6-stations/g;s/a6_frame/a6_stations/g' "$z/example.sh" >"$d/example.sh"
sed '/^for x,r in zip/,$d' "$d/section.py" >"$d/cap_integral.py"
