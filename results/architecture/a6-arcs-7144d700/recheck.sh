set -euo pipefail
d=target/review/a6-arcs
bash "$d/example.sh" read current-reader
for tag in old new; do
    lib=.
    if test "$tag" = old; then lib="$1:.";fi
    PYTHONPATH="$lib" python "$d/inspect_arc.py" emit | "$d/current-reader" >"$d/check-$tag.jsonl"
    cmp "$d/check-$tag.jsonl" "$d/$tag-read.jsonl"
done
python "$d/inputs.py" | "$d/current-reader" >"$d/check-new-placements.jsonl"
cmp "$d/check-new-placements.jsonl" "$d/new.jsonl"
python "$d/oriented.py" emit | "$d/current-reader" >"$d/check-oriented-read.jsonl"
cmp "$d/check-oriented-read.jsonl" "$d/oriented-read.jsonl"
