set -eu
d=target/review/a6-inertia-frame
until test -e "$d/ready"; do sleep 1; done
python -m pytest -q tests/integration/test_short_step_rims.py --tb=short >"$d/focused.log" 2>&1 || { tail -20 "$d/focused.log"; exit 1; }
tail -2 "$d/focused.log"
python "$d/seams.py" >"$d/seams-final.jsonl"
cmp "$d/seams-old.jsonl" "$d/seams-final.jsonl"
python "$d/screen.py" after >"$d/after.jsonl"
python "$d/table.py" after
python "$d/stages.py" >"$d/stages-new.jsonl"
python "$d/neighborhood.py" >"$d/neighbor-new.jsonl"
python "$d/edges.py" >"$d/after-edges.jsonl"
