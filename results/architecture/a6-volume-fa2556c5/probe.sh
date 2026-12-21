set -eu
d=target/review/a6-volume
b=crates/solidgrad-booleans/src
git diff --quiet HEAD -- "$b/api.rs" "$b/arc_opening/tangent.rs"
cp "$b/api.rs" "$d/base-api.rs"
cp "$b/arc_opening/tangent.rs" "$d/base-tangent.rs"
trap 'cp "$d/base-api.rs" "$b/api.rs"; cp "$d/base-tangent.rs" "$b/arc_opening/tangent.rs"' EXIT
python "$d/instrument.py"
bash "$d/example.sh" probe probe
"$d/probe" <"$d/programs.jsonl" >"$d/probe.jsonl" 2>"$d/trace.log"
cmp "$d/probe.jsonl" "$d/after-native.jsonl"
