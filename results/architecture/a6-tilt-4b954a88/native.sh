set -eu
D=target/review/a6-tilt
bash "$D/example.sh" native native
python "$D/native.py" >"$D/inputs.jsonl"
"$D/native" <"$D/inputs.jsonl" >"$D/native.jsonl"
