set -eu
d=target/review/a6-local
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-local-reg/small.jsonl
