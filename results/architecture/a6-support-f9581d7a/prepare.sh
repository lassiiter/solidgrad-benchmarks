set -eu
q=target/review/a6-support
cp target/review/a6-mixed/checks/new-time "$q/checks/old-time"
for name in heap time; do bash "$q/checks/build.sh" "$name" "new-$name"; done
"$q/checks/new-heap" <"$q/checks/edits.jsonl" >"$q/checks/new-heap.jsonl"
