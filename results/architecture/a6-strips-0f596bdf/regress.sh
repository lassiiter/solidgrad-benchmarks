set -eu
s=target/review/a6-preserve
b=../solidgrad-benchmarks/results/architecture
u=$b/a6-support-f9581d7a
case $1 in
 setup)
    mkdir -p "$s"
    sed 's/a6-support/a6-preserve/g;s/a6_support/a6_preserve/g' "$u/setup.sh" >"$s/setup.sh"
    bash "$s/setup.sh"
    sed 's/a6-mixed-afae0450/a6-support-f9581d7a/g' "$u/replay_cost.py" >"$s/replay_cost.py"
    ;;
 python)
    bash "$s/verify.sh" python
    cmp <(gzip -dc "$u/after.jsonl.gz") "$s/after.jsonl"
    python target/review/a6-strips/neighbors.py "$s/near.jsonl"
    python -I validation/idr/compatibility.py >"$s/idr.json"
    ;;
 cost)
    for f in heap time; do bash "$s/checks/build.sh" "$f" "new-$f"; done
    "$s/checks/new-heap" <"$s/checks/edits.jsonl" >"$s/checks/new-heap.jsonl"
    cp target/review/a6-support/checks/new-time "$s/checks/old-time"
    python "$s/checks/paired.py"
    python "$s/replay_cost.py" >"$s/replay-cost.json"
    ;;
 *) bash "$s/verify.sh" "$1";;
esac
