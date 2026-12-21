set -eu
q=target/review/a6-support
python -B "$q/motion.py" >"$q/motion-after.jsonl"
for f in limits additional band clearance; do
    python -B "$q/$f.py" >"$q/$f.jsonl"
done
