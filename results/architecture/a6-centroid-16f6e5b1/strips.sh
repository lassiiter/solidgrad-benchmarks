set -eu
d=target/review/a6-centroid
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-centroid-reg/small.jsonl
