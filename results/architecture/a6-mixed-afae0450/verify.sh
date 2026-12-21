set -eu
d=target/review/a6-mixed
case $1 in
 python)
    python -B "$d/measure_mixed.py" >"$d/after.jsonl"
    python -B "$d/near.py" >"$d/near.jsonl"
    bash "$d/checks/validate.sh" python
    ;;
 rust)
    bash "$d/checks/validate.sh" rust
    cargo clippy --release --locked --offline -p solidgrad-core -p solidgrad-booleans --lib --test slot_history >"$d/clippy.log" 2>&1
    ;;
 budget)
    bash "$d/checks/validate.sh" budget
    ;;
esac
