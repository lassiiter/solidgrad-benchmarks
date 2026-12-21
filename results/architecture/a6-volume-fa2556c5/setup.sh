set -eu
d=target/review/a6-volume
b=../solidgrad-benchmarks/results/architecture
l=$b/a6-closure-a0b5f546
z=$b/a6-frame-ecd83056
h=$b/a6-stations-d25265e2
j=$b/a6-local-1c54c472
for f in programs control after-native;do gzip -dc "$l/$f.jsonl.gz" >"$d/$f.jsonl";done
gzip -dc "$b/a6-strips-0f596bdf/input.jsonl.gz" >"$d/input.jsonl"
gzip -dc "$j/after.jsonl.gz" >"$d/before.jsonl"
gzip -dc "$h/before.jsonl.gz" >"$d/pre-stations.jsonl"
cp "$z/"{design.py,placed.py,screen.py,neighborhood.py,edges.py,diagnose.py} "$d/"
sed 's/a6-inertia-frame/a6-volume/g;s/a6_frame/a6_volume/g' "$z/example.sh" >"$d/example.sh"
cp "$h/"{export_cost.py,sample.py,rotations.py,local.py} "$d/"
cp "$j/"{inputs.py,frames.py,read.rs,geometry.py,placements.py,integrate.py,oriented.py} "$d/"
python "$d/local.py" >"$d/local.jsonl"
p=$b/a6-cap-frames-e76135fb
cp "$p/"{paired_export.py,flux.py,links_uv.py,axes.py} "$d/"
cp "$b/a6-tilt-4b954a88/"{explore.py,wider.py,boundary.py,check.py} "$d/"
cp "$b/a6-pcurve-42ba75b9/"{trace.py,closest.py,rounding.py} "$d/"
cp "$p/supports.py" "$d/"
