set -eu
p=target/review/a6-tilt
maturin develop --release --locked --uv >"$p/build.log" 2>&1
sha256sum python/solidgrad/*.so
touch "$p/ready"
unset RAYON_NUM_THREADS
cargo test --release --locked --offline --no-fail-fast >"$p/release.log" 2>&1
bash "$p/regress.sh" rust >"$p/rust.log" 2>&1
cargo clippy --release --locked --offline -p solidgrad-step --lib >"$p/clippy.log" 2>&1
bash "$p/wheel.sh" >"$p/wheel-result" 2>"$p/wheel.log"
tail -n+3 "$p/wheel-result" >"$p/idr-wheel.json"
head -2 "$p/wheel-result"
export RAYON_NUM_THREADS=1
bash "$p/prep.sh" >"$p/prep.log" 2>&1
