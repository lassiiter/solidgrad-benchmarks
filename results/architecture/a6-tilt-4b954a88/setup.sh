set -eu
D=target/review/a6-tilt
b=../solidgrad-benchmarks/results/architecture
z=$b/a6-frame-ecd83056
for f in regress.sh verify.sh prep.sh timing.sh regression.py;do
    sed 's/a6-inertia-frame/a6-tilt/g;s/a6-step-reg/a6-inertia-frame-reg/g;s/a6-step-51f1d244/a6-frame-ecd83056/g' "$z/$f" >"$D/$f"
done
bash "$D/regress.sh" setup
cp "$z/"{signed.py,neighborhood.py,design.py,placed.py,screen.py,edges.py} "$D/"
l=$b/a6-closure-a0b5f546
for f in programs after-native control;do gzip -dc "$l/$f.jsonl.gz" >"$D/$f.jsonl";done
gzip -dc "$b/a6-strips-0f596bdf/input.jsonl.gz" >"$D/input.jsonl"
