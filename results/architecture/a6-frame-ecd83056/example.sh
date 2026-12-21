set -eu
d=target/review/a6-inertia-frame
e=crates/solidgrad-core/examples
i=a6_frame_$1
test ! -e "$e/$i.rs"
cp "$d/$1.rs" "$e/$i.rs"
trap 'mv "$e/$i.rs" "$d/ran_$1.rs"' EXIT
cargo build --release --locked --offline -p solidgrad-core --example "$i" "${@:3}"
cp target/release/examples/$i "$d/$2"
