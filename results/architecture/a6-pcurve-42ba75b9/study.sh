set -euo pipefail
d=target/review/a6-pcurve
python "$d/trace.py" >"$d/test.jsonl"
python "$d/emit.py" | "$1" >"$d/read.jsonl"
python "$d/probe.py" >"$d/probe.jsonl"
