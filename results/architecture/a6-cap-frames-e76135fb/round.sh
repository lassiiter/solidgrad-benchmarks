set -euo pipefail
d=target/review/a6-cap-frames
python "$d/placements.py" >"$d/placements.jsonl"
python "$d/integrate.py" >"$d/caps.jsonl"
python "$d/oriented.py" >"$d/oriented.jsonl"
bash "$d/example.sh" read new-read
python "$d/inputs.py" | "$d/new-read" >"$d/new.jsonl"
python "$d/oriented.py" emit | "$d/new-read" >"$d/oriented-read.jsonl"
