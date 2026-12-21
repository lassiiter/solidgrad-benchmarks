set -eu
d=target/review/a6-cap-frames
bash "$d/regress.sh" strips
python "$d/neighbors.py" target/review/a6-cap-frames-reg/small.jsonl
