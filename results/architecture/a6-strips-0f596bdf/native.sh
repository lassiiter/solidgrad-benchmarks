set -eu
h=target/review/a6-strips
bash "$h/example.sh" inspect inspect
"$h/inspect" <"$h/input.jsonl" >"$h/$1-native.jsonl"
bash "$h/run-cost.sh" "$1"
