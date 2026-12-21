set -eu
d=target/review/a6-tilted-mesh
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-tilted-mesh-reg/small.jsonl
