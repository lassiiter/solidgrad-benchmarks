set -eu
D=target/review/a6-tilt
for name in old0 new0 new1 old1;do
    if [[ $name == old* ]];then
        PYTHONPATH="$1:." python "$D/cost.py" >"$D/$name.jsonl"
    else
        python "$D/cost.py" >"$D/$name.jsonl"
    fi
done
