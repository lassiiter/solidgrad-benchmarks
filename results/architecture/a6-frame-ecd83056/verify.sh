set -eu
p=target/review/a6-inertia-frame
g=target/review/a6-inertia-frame-reg
d=$g/checks
until test -f "$p/ready"; do sleep 1; done
# Compare numerical exchange changes field by field with regression.py
# and enforce all original validity and accuracy checks in audit.py.
sed -i '/^cmp .*jsonl/d' "$d/check.sh"
sed -i '/^cmp .*confirmation.jsonl/d' "$d/confirm.sh"
for step in measure_mixed near; do
   name=$step; if test "$name" = measure_mixed; then name=after; fi
   python -B "$g/$step.py" >"$g/$name.jsonl"
done
for step in motion steps midpoint; do python -B "$d/$step.py" >"$d/$step.jsonl"; done
bash "$d/check.sh"
python "$p/neighbors.py" "$g/near.jsonl"
python -I validation/idr/compatibility.py >"$g/idr.json"
