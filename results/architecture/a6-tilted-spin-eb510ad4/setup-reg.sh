set -eu
d=target/review/a6-tilted-spin
b=../solidgrad-benchmarks/results/architecture
z=$b/a6-frame-ecd83056
t=$b/a6-tilt-4b954a88
for f in regress.sh verify.sh prep.sh timing.sh regression.py;do
    sed 's/a6-inertia-frame/a6-tilted-spin/g;s/a6-step-reg/a6-tilted-mesh-reg/g;s/a6-step-51f1d244/a6-volume-fa2556c5/g' "$z/$f" >"$d/$f"
done
bash "$d/regress.sh" setup
sed 's/a6-tilt/a6-tilted-spin/g' "$t/release.sh" >"$d/release.sh"
cp "$t/"{explore.py,wider.py,boundary.py,check.py} "$d/"
sed -i 's/-p solidgrad-step --lib/-p solidgrad-tessellate --lib/' "$d/release.sh"
