set -euo pipefail
d=target/review/a6-arcs
for k in old new;do
    lib=.
    if test "$k" = old;then lib="$1:.";fi
    PYTHONPATH="$lib" python "$d/inspect_arc.py" "$k" >"$d/$k-shape.jsonl"
    PYTHONPATH="$lib" python "$d/inspect_arc.py" emit | "$2" >"$d/$k-read.jsonl"
done
python "$d/inspect_arc.py" flux >"$d/closure.jsonl"
