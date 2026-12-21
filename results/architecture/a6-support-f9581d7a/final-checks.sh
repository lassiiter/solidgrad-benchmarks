set -eu
q=target/review/a6-support
python -m pytest -q -rs tests >"$q/checks/pytest.log" 2>&1 || { tail -25 "$q/checks/pytest.log"; exit 1; }
tail -1 "$q/checks/pytest.log"
bash "$q/verify.sh" budget >"$q/budget.log" 2>&1 || { tail -12 "$q/budget.log"; exit 1; }
tail -3 "$q/budget.log"
python "$q/checks/paired.py"
python "$q/replay_cost.py" >"$q/replay-cost.json"
tail -6 "$q/replay-cost.json"
