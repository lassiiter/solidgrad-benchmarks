set -eu
d=target/review/a6-mixed
example=crates/solidgrad-core/examples/a6_mixed_trace.rs
src=crates/solidgrad-booleans/src
test ! -e "$example"
git diff --exit-code HEAD -- "$src"
python "$d/probe.py"
git diff -- "$src" >"$d/probe.patch"
cp "$d/trace.rs" "$example"
trap 'git apply -R "$d/probe.patch"; mv "$example" "$d/executed.rs"' EXIT
cargo build --release --offline --locked -p solidgrad-core --example a6_mixed_trace
