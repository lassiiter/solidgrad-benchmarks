set -eu
d=target/review/a6-junction
unset RAYON_NUM_THREADS
cargo test --release --locked --offline --no-fail-fast >"$d/rust.log" 2>&1 || { rg -n 'FAILED|failed:|^error|panicked' "$d/rust.log" | tail -28; exit 1; }
cargo test --release --locked --offline -p solidgrad-core --features architecture-trace --test trace_work --test trace_rim_motion --test trace_fillet_history --test trace_plate_inertia --test trace_slot_wall -- --nocapture >"$d/traced.log" 2>&1
PYO3_PYTHON=$(command -v python) cargo check --release --workspace --all-targets --locked --offline >"$d/workspace.log" 2>&1
tail -3 "$d/workspace.log"
