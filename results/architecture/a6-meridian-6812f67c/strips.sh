set -eu
d=target/review/a6-meridian
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-meridian-reg/small.jsonl
