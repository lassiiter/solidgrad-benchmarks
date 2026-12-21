set -eu
d=target/review/a6-notch
b=../solidgrad-benchmarks/results/architecture
w=$b/a6-wall-955e49f1
e=crates/solidgrad-core/examples
gzip -dc "$w/input.jsonl.gz" >"$d/input.jsonl"
test ! -e "$e/mesh_cost.rs"
test ! -e "$e/a6_notch.rs"
cp "$d/native.rs" "$e/a6_notch.rs"
trap 'mv "$e/a6_notch.rs" "$d/ran.rs"' EXIT
cargo build --release --locked --offline -p solidgrad-core --features architecture-trace --example a6_notch --example architecture_trace
mv "$e/a6_notch.rs" "$d/ran.rs"
trap - EXIT
target/release/examples/a6_notch <"$d/input.jsonl" >"$d/native.jsonl"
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
cp "$w/trace.rs" "$w/cost.py" "$d/"
sed 's@a6-wall@a6-notch@g' "$w/cost.sh" >"$d/cost.sh"
bash "$d/cost.sh"
