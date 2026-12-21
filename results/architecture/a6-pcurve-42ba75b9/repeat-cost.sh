set -eu
p=target/review/a6-pcurve
bash "$p/second.sh" "$1" >"$p/second.jsonl"
python "$p/paired_export.py" "$1" >"$p/paired-export.jsonl"
