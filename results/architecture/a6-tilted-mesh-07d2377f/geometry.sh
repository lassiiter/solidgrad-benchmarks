set -eu
t=target/review/a6-tilted-mesh
for name in reverse rates extra split_rate;do python "$t/$name.py" >"$t/$name.jsonl";done
for name in analytic pose;do python "$t/analytic.py" "$name" >"$t/$name-new.jsonl";done
bash "$t/step.sh"
python "$t/axes.py" >"$t/axes-new.jsonl"
bash "$t/round.sh" "$1"
python "$t/inspect_arc.py" flux >"$t/closure.jsonl"
