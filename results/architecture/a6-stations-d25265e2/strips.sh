set -eu
d=target/review/a6-stations
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-stations-reg/small.jsonl
