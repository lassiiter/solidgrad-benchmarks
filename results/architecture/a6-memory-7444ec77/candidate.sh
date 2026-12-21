set -eu
d=target/review/a6-memory
bash "$d/build.sh" heap new-heap
"$d/new-heap" <"$d/edits.jsonl" >"$d/new-heap.jsonl"
bash "$d/build.sh" time new-time
python "$d/profile.py" new
"$d/new-profile" <"$d/edits.jsonl" >"$d/new-profile.jsonl"
