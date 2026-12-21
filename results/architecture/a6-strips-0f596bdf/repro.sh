# Run only in a disposable clone on the named revision for each stage.
set -eu
h=target/review/a6-strips
s=target/review/a6-preserve
export PYTHONPATH=. RAYON_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$1" in
 before)
    bash "$h/setup.sh"
    bash "$h/regress.sh" setup
    mkdir -p target/review/a6-support/checks
    bash "$s/checks/build.sh" time reference
    cp "$s/checks/reference" target/review/a6-support/checks/new-time
    python -B "$h/sections.py" >"$h/control.jsonl"
    python -B "$h/conditioning.py" >"$h/large.jsonl"
    bash "$h/trial.sh" before
    bash "$h/native.sh" before
    ;;
 pilot)
    git apply "$h/pilot.patch"
    bash "$h/trial.sh" pilot 15_
    python -B "$h/scale.py" >"$h/scale-pilot.jsonl"
    python -B "$h/edits.py" 15_ >"$h/edits-pilot.jsonl"
    git apply -R "$h/pilot.patch"
    git apply "$h/unchecked.patch"
    maturin develop --release --locked --uv
    python -B "$h/edits.py" >"$h/unchecked.jsonl"
    git apply -R "$h/unchecked.patch"
    ;;
 verified)
    bash "$h/trial.sh" verified
    bash "$h/native.sh" verified
    python -B "$h/scale.py" >"$h/verified-scale.jsonl"
    python -B "$h/edits.py" >"$h/verified-edits.jsonl"
    python "$h/audit.py" >"$h/summary.json"
    sed 's/gap=2e-4 if i<6 else 2e-2/gap=5e-7/' "$s/near.py" >"$h/small.py"
    python -B "$h/small.py" >"$h/small.jsonl"
    python "$h/neighbors.py" "$h/small.jsonl"
    bash "$h/regress.sh" rust
    bash "$h/regress.sh" python
    bash "$h/wheel.sh"
    bash "$h/regress.sh" cost
    bash "$h/regress.sh" budget
    ;;
esac
