# Run at the root of a dedicated SolidGrad checkout with validation dependencies.
set -eu
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=target/review/a6-tilt
G=target/review/a6-tilt-reg
case "$1" in
 base)
    bash "$D/setup.sh"
    maturin build --locked --release --offline --out "$D/base-wheel" -i "$(command -v python)"
    uv pip install --offline --no-deps --target "$D/baseline" "$D"/base-wheel/*.whl
    for f in explore wider boundary;do
        name=$f
        if test "$f" != explore;then name=$f-old;fi
        PYTHONPATH="$D/baseline:." python "$D/$f.py" old >"$D/$name.jsonl"
    done
    mkdir -p target/review/a6-inertia-frame-reg/checks
    bash "$G/checks/build.sh" time old-time
    cp "$G/checks/old-time" target/review/a6-inertia-frame-reg/checks/new-time
    ;;
 after)
    bash "$D/release.sh"
    bash "$D/paired.sh" "$D/baseline"
    bash "$D/native.sh"
    python "$D/boundary.py" new >"$D/boundary-new.jsonl"
    python "$D/integrate.py" >"$D/integrate.jsonl"
    bash "$D/verify.sh"
    bash "$D/strips.sh"
    python "$D/regression.py" >"$D/regression.json"
    bash "$D/timing.sh"
    bash "$D/cost.sh" "$D/baseline"
    python "$D/audit.py" >"$D/summary.json"
    ;;
esac
