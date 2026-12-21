set -eu
t=target/review/a6-inertia-frame
g=target/review/a6-inertia-frame-reg
d=$g/checks
for f in heap time; do bash "$d/build.sh" "$f" "new-$f"; done
"$d/new-heap" <"$d/edits.jsonl" >"$d/new-heap.jsonl"
cp target/review/a6-step-reg/checks/new-time "$d/old-time"
sed '/^o=\$b\/a5-order/,$d' "$d/budget.sh" >"$t/prebudget.sh"
bash "$t/prebudget.sh"
