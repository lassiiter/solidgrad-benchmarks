set -eu
d=target/review/a6-mixed
bash "$d/cost.sh"
for f in heap time; do mv "$d/$f.jsonl" "$d/$1-$f.jsonl"; done
