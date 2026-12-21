set -eu
d=target/review/a6-mixed
cargo test --release --locked --offline -p solidgrad-core --test slot_history -p solidgrad --test tangent_opening
maturin develop --release --locked --uv
python -c 'from solidgrad import _solidgrad as sg; import hashlib;print(sg.__file__,hashlib.sha256(open(sg.__file__,"rb").read()).hexdigest())'
