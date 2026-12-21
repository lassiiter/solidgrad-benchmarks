set -eu
p=target/review/a6-cap-frames
for run in after2 before2 before3 after3 before4 after4 after5 before5; do
    if [[ "$run" = before* ]]; then
        python "$p/export_cost.py" "$1" >"$p/$run.jsonl"
    else
        python "$p/export_cost.py" >"$p/$run.jsonl"
    fi
done
