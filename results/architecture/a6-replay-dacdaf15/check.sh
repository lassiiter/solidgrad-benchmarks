set -eu
d=target/review/a6-replay
b=../solidgrad-benchmarks/results/architecture
j=$b/a6-junction-c86a9091
v=$b/a6-notch-8386d5c2
sha256sum python/solidgrad/_solidgrad.abi3.so
python -B "$d/switch.py" >"$d/results.jsonl"
python -B "$d/adjacent.py" >"$d/poses.jsonl"
python -B "$v/measure.py" >"$d/wall-regression.jsonl"
cmp "$v/after.jsonl" "$d/wall-regression.jsonl"
python -B "$v/neighbors.py" >"$d/tilted.jsonl"
cmp "$v/neighbors.jsonl" "$d/tilted.jsonl"
cp "$j/measure_junction.py" "$j/control.jsonl" "$d/"
python -B "$d/measure_junction.py" >"$d/junction-regression.jsonl"
cmp "$j/results.jsonl" "$d/junction-regression.jsonl"
python -B "$j/adjacent.py" >"$d/posed-junctions.jsonl"
cmp "$j/adjacent.jsonl" "$d/posed-junctions.jsonl"
python -m pytest -q tests >"$d/pytest.log" 2>&1 || { tail -24 "$d/pytest.log"; exit 1; }
tail -2 "$d/pytest.log"
bash "$d/confirm.sh" >"$d/confirm.log" 2>&1 || { tail -10 "$d/confirm.log"; exit 1; }
tail -4 "$d/confirm.log"
