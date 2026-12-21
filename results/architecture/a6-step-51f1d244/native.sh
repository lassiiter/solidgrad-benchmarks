set -eu
p=target/review/a6-step
bash "$p/example.sh" inspect inspect
"$p/inspect" <"$p/programs.jsonl" >"$p/rebuilt.jsonl"
cmp "$p/rebuilt.jsonl" "$p/after-native.jsonl"
