set -eu
d=target/review/a6-volume
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-volume-reg/small.jsonl
