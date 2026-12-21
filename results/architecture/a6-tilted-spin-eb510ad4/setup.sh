set -eu
d=target/review/a6-tilted-spin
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
sed 's/a6-inertia-frame/a6-tilted-spin/g;s/a6_frame/a6_tilted_spin/g' "$z/example.sh" >"$d/example.sh"
cp "$h/"{export_cost.py,sample.py,rotations.py,local.py} "$d/"
cp "$j/"{inputs.py,frames.py,read.rs,geometry.py,placements.py,integrate.py,oriented.py} "$d/"
python "$d/local.py" >"$d/local.jsonl"
p=$b/a6-cap-frames-e76135fb
cp "$p/"{paired_export.py,flux.py,links_uv.py,axes.py} "$d/"
cp "$b/a6-tilt-4b954a88/"{explore.py,wider.py,boundary.py,check.py} "$d/"
cp "$b/a6-pcurve-42ba75b9/"{trace.py,closest.py,rounding.py} "$d/"
cp "$p/supports.py" "$d/"
o=$b/a6-volume-fa2556c5
mv "$d/after-native.jsonl" "$d/old-native.jsonl"
gzip -dc "$o/after-native.jsonl.gz" >"$d/after-native.jsonl"
cp "$o/"{rates.py,reverse.py,extra.py,split_rate.py,cost.py} "$d/"
cp "$b/a6-arcs-7144d700/inspect_arc.py" "$d/"
cp "$b/a6-meridian-6812f67c/"{analytic.py,compare.py} "$d/"
gzip -dc "$o/extra-new.jsonl.gz" >"$d/extra-new.jsonl"
src=$b/a6-stock-64872309
cp "$src/"{costs.py,study.py,refusal.py,memory.rs} "$d/"
gzip -dc "$src/reverse.jsonl.gz" >"$d/original.jsonl"
prev=$b/a6-centroid-16f6e5b1
cp "$prev/"{shift.py,mesh.py} "$d/"
gzip -dc "$prev/reverse.jsonl.gz" >"$d/original.jsonl"
src=$b/a6-tilted-mesh-07d2377f
cp "$src/"{spin.py,probes.py,paired.py,seams.py} "$d/"
gzip -dc "$src/reverse.jsonl.gz" >"$d/original.jsonl"
