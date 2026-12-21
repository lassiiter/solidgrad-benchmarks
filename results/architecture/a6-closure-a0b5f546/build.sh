set -eu
t=target/review/a6-closure
maturin develop --release --locked --uv >"$t/build.log" 2>&1 || { tail -12 "$t/build.log"; exit 1; }
sha256sum python/solidgrad/_solidgrad.abi3.so
python -B "$t/scale.py" >"$t/after-scale.jsonl"
while [ $(wc -l <"$t/after-native.jsonl") -lt 337 ]; do sleep 2; done
python -B "$t/screen.py" after >"$t/after.jsonl"
python "$t/review.py" after
