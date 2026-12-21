set -euo pipefail
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=target/review/a6-pcurve
b=../solidgrad-benchmarks/results/architecture
y=$b/a6-cap-frames-e76135fb
j=$b/a6-local-1c54c472
bash "$d/setup.sh"
bash "$d/example.sh" read new-read
bash "$d/step.sh"
for k in axes placements oriented;do
    out=$k
    if test "$k" = axes;then out=axes-new;fi
    python "$d/$k.py" >"$d/$out.jsonl"
done
python "$d/inputs.py" | "$d/new-read" >"$d/new.jsonl"
python "$d/oriented.py" emit | "$d/new-read" >"$d/oriented-read.jsonl"
for k in after neighbor sample-new axes-new placements;do cmp "$d/$k.jsonl" <(gzip -dc "$y/$k.jsonl.gz");done
for k in rotation-new supports-new new oriented oriented-read;do cmp "$d/$k.jsonl" <(gzip -dc "$j/$k.jsonl.gz");done
cmp "$d/edges.jsonl" <(gzip -dc "$b/a6-frame-ecd83056/after-edges.jsonl.gz")
cmp "$d/tilt.jsonl" <(gzip -dc "$b/a6-tilt-4b954a88/new.jsonl.gz")
cmp "$d/boundary.jsonl" <(gzip -dc "$b/a6-tilt-4b954a88/boundary-new.jsonl.gz")
bash "$d/study.sh" "$d/new-read"
for k in closest rounding partial arcs arc_sign; do python "$d/$k.py" >"$d/$k.jsonl";done
python "$d/emit_arc.py" | "$d/new-read" >"$d/arc-read.jsonl"
for k in axes neighborhood; do python "$d/arc_more.py" "$k" >"$d/arc-$k.jsonl";done
python -I validation/idr/compatibility.py >"$d/idr.json"
cmp "$d/idr.json" "$y/idr.json"
python -m pytest -q tests/integration/test_short_step_rims.py
bash "$d/repeat-cost.sh" "$1"
python "$d/audit.py" >"$d/summary.json"
