set -eu
p=target/review/a6-inertia-frame
for run in before0 after0 after1 before1; do
    if [[ "$run" = before* ]]; then
        python "$p/export_cost.py" "$1" >"$p/$run.jsonl"
    else
        python "$p/export_cost.py" >"$p/$run.jsonl"
    fi
done
