set -eu
d=target/review/a6-tilted-spin
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-tilted-spin-reg/small.jsonl
