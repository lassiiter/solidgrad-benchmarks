set -eu
p=target/review/a6-step
until test -f "$p/ready"; do sleep 1; done
python -m pytest -q tests/integration/test_short_step_rims.py >"$p/focused.log" 2>&1 || { tail -22 "$p/focused.log"; exit 1; }
tail -2 "$p/focused.log"
bash "$p/regress.sh" python >"$p/python.log" 2>&1 || { tail -26 "$p/python.log"; exit 1; }
tail -10 "$p/python.log"
bash "$p/regress.sh" strips >"$p/strips.log" 2>&1
