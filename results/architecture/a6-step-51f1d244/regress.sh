set -eu
t=target/review/a6-step
g=target/review/a6-step-reg
b=../solidgrad-benchmarks/results/architecture
e=$b/a6-strips-0f596bdf
case "$1" in
 setup)
    sed 's/a6-preserve/a6-step-reg/g;s/a6_preserve/a6_step_reg/g;s@target/review/a6-strips/neighbors.py@target/review/a6-step/neighbors.py@;s@target/review/a6-support/checks/new-time@target/review/a6-closure-reg/checks/new-time@' "$e/regress.sh" >"$t/prior.sh"
    mkdir -p "$g"
    cp "$e/neighbors.py" "$t/"
    bash "$t/prior.sh" setup
    sed -i 's/a6-support-f9581d7a/a6-closure-a0b5f546/g' "$g/replay_cost.py"
    sed 's/a6-strips/a6-step/g' "$e/wheel.sh" >"$t/wheel.sh"
    mkdir -p "$t/strips"
    cp "$e/"{screen.py,edits.py} "$t/strips/"
    for f in input control;do gzip -dc "$e/$f.jsonl.gz" >"$t/strips/$f.jsonl";done
    ;;
 strips)
    python -B "$t/strips/screen.py" >"$t/strips/verified.jsonl"
    python -B "$t/strips/edits.py" >"$t/strips/verified-edits.jsonl"
    for f in verified verified-edits; do cmp <(gzip -dc "$e/$f.jsonl.gz") "$t/strips/$f.jsonl";done
    sed 's/gap=2e-4 if i<6 else 2e-2/gap=5e-7/' "$g/near.py" >"$g/small.py"
    python -B "$g/small.py" >"$g/small.jsonl"
    cmp <(gzip -dc "$e/small.jsonl.gz") "$g/small.jsonl"
    ;;
 rust)
    sed '/^cargo test .*--no-fail-fast/d' "$g/checks/regress.sh" >"$g/checks/remaining.sh"
    sed -i 's@regress.sh@remaining.sh@g' "$g/checks/validate.sh"
    bash "$t/prior.sh" rust
    ;;
 *) bash "$t/prior.sh" "$1";;
esac
