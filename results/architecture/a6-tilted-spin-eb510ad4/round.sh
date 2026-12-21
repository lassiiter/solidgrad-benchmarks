set -euo pipefail
d=target/review/a6-tilted-spin
python "$d/placements.py" >"$d/placements.jsonl"
python "$d/integrate.py" >"$d/caps.jsonl"
python "$d/oriented.py" >"$d/oriented.jsonl"
python "$d/inputs.py" | "$1" >"$d/new.jsonl"
python "$d/oriented.py" emit | "$1" >"$d/oriented-read.jsonl"
