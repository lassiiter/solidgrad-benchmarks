set -eu
d=target/review/a6-mixed
bash "$d/example.sh" native native --features architecture-trace
"$d/native" <"$d/input.jsonl" >"$d/native.jsonl"
bash "$d/run-cost.sh" after
