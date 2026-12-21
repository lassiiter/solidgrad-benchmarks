set -eu
d=target/review/a6-stock
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-stock-reg/small.jsonl
