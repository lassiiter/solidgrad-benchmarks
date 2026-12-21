set -eu
d=target/review/a6-replay
e=crates/solidgrad-core/examples
i=a6_replay_$1
test ! -e "$e/$i.rs"
cp "$d/$1.rs" "$e/$i.rs"
trap 'mv "$e/$i.rs" "$d/$i.rs"' EXIT
cargo build --release --offline --locked -p solidgrad-core --example "$i"
target/release/examples/$i <"$d/neighbor-input.jsonl" >"$d/$2.jsonl"
