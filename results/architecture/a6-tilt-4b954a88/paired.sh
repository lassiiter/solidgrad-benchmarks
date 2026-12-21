set -eu
D=target/review/a6-tilt
PYTHONPATH="$1:." python "$D/check.py" old >"$D/old.jsonl"
python "$D/check.py" new >"$D/new.jsonl"
python -m pytest -q tests/integration/test_short_step_rims.py --tb=short >"$D/focused.log"
tail -2 "$D/focused.log"
