set -eu
d=target/review/a6-mixed
python "$d/cost.py"
trap 'mv crates/solidgrad-core/examples/wall_{time,heap}.rs "$d/"' EXIT
cargo build --release --locked --offline -p solidgrad-core --example wall_time --example wall_heap
target/release/examples/wall_heap <"$d/input.jsonl" >"$d/heap.jsonl"
target/release/examples/wall_time <"$d/input.jsonl" >"$d/time.jsonl"
