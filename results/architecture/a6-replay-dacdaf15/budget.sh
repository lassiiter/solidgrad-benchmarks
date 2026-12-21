set -eu
d=target/review/a6-replay
b=../solidgrad-benchmarks/results/architecture
w=$b/a6-wall-955e49f1
e=crates/solidgrad-core/examples
test ! -e "$e/mesh_cost.rs"
cargo build --release --locked --offline -p solidgrad-core --features architecture-trace --example architecture_trace
for mode in recorded-mesh recorded-fillet; do
    name=recorded
    if [ "$mode" = recorded-fillet ]; then name=fillet-trace; fi
    python -m benchmarks.gradients.native_trace target/release/examples/architecture_trace --"$mode" >"$d/$name.json"
done
cp ../solidgrad-benchmarks/experiments/architecture/mesh_cost.rs "$e/"
trap 'mv "$e/mesh_cost.rs" "$d/"' EXIT
cargo build --release --locked --offline -p solidgrad-core --example mesh_cost
mv "$e/mesh_cost.rs" "$d/"
trap - EXIT
o=$b/a5-order-f266e8be
cp "$o/budget.py" "$d/"
for f in times repeat; do target/release/examples/mesh_cost <"$o/input.json" >"$d/$f.json"; done
python "$d/budget.py" times repeat
for mode in heap time; do bash "$d/run.sh" "$mode" "after-$mode"; done
