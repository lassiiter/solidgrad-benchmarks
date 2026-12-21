set -eu
h=target/review/a6-strips
maturin develop --release --locked --uv >"$h/$1.log" 2>&1 || { tail -18 "$h/$1.log"; exit 1; }
sha256sum python/solidgrad/_solidgrad.abi3.so
python -B "$h/screen.py" "${2:-}" >"$h/$1.jsonl"
