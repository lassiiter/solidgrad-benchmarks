set -eu
d=target/review/a6-tilted-mesh
python "$d/screen.py" after >"$d/after.jsonl"
python "$d/neighborhood.py" >"$d/neighbor.jsonl"
python "$d/edges.py" >"$d/edges.jsonl"
python "$d/check.py" new >"$d/tilt.jsonl"
python "$d/boundary.py" new >"$d/boundary.jsonl"
python "$d/sample.py" >"$d/sample-new.jsonl"
python "$d/rotations.py" >"$d/rotation-new.jsonl"
python "$d/supports.py" >"$d/supports-new.jsonl"
