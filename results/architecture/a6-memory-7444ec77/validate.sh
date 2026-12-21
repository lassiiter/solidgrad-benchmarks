set -eu
d=target/review/a6-memory
b=../solidgrad-benchmarks/results/architecture
r=$b/a6-replay-dacdaf15
v=$b/a6-notch-8386d5c2
case $1 in
 build)
    maturin develop --release --locked --uv
    python -c 'import solidgrad._solidgrad as s,hashlib;print(s.__file__,hashlib.sha256(open(s.__file__,"rb").read()).hexdigest())'
    cargo test --release --locked --offline -p solidgrad-core --features architecture-trace --test trace_slot_wall --test slot_history
    ;;
 rust)
    bash "$d/regress.sh"
    cargo clippy --release --locked --offline -p solidgrad-core -p solidgrad-tessellate --features architecture-trace --lib --test trace_slot_wall >"$d/clippy.log" 2>&1
    ;;
 python)
    for script in motion steps midpoint; do
        python -B "$d/$script.py" >"$d/$script.jsonl"
        cmp "$r/$script.jsonl" "$d/$script.jsonl"
    done
    bash "$d/check.sh"
    for name in poses results; do cmp "$r/$name.jsonl" "$d/$name.jsonl"; done
    cmp "$v/wall.jsonl" "$d/wall.jsonl"
    python -c "import json;assert json.load(open('$d/ordinary.json'))['checks']==json.load(open('$v/ordinary.json'))['checks']"
    ;;
 budget)
    bash "$d/budget.sh"
    for f in recorded fillet-trace; do cmp "$d/$f.json" "$v/$f.json"; done
    ;;
esac
