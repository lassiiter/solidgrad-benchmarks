set -eu
D=target/review/a6-tilt
until test -f "$D/ready";do sleep 1;done
bash "$D/regress.sh" strips
python "$D/neighbors.py" target/review/a6-tilt-reg/small.jsonl
for f in screen edges neighborhood signed; do
 case "$f" in
    screen) file=after;;
    edges) file=after-edges;;
    neighborhood) file=neighbor-new;;
    signed) file=signed-new;;
 esac
 if test "$f" = screen; then python "$D/screen.py" after >"$D/$file.jsonl"
 else python "$D/$f.py" >"$D/$file.jsonl"; fi
 if test "$f" != signed; then
    cmp "$D/$file.jsonl" <(gzip -dc "../solidgrad-benchmarks/results/architecture/a6-frame-ecd83056/$file.jsonl.gz")
 fi
done
