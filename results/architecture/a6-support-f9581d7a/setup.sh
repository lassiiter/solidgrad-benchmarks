set -eu
q=target/review/a6-support
a=../solidgrad-benchmarks/results/architecture/a6-mixed-afae0450
gzip -dc "$a/input.jsonl.gz" >"$q/input.jsonl"
cp "$a/"{control.jsonl,measure_mixed.py,oracle.py,near.py,cost.py,trace.rs} "$q/"
for name in setup-checks verify test-cases example run-cost cost native; do
    sed 's/a6-mixed/a6-support/g; s/a6_mixed/a6_support/g' "$a/$name.sh" >"$q/$name.sh"
done
bash "$q/setup-checks.sh"
cp "$a/../a6-memory-7444ec77/paired.py" "$q/checks/"
