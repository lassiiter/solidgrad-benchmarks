set -eu
p=target/review/a6-cap-frames
for k in old new new old new old old new old new new old;do
    if test "$k" = old;then
        python "$p/export_cost.py" "$1"
    else
        python "$p/export_cost.py"
    fi
done
