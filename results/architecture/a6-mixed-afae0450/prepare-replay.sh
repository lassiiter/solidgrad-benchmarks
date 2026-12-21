set -eu
d=target/review/a6-mixed/checks
m=../solidgrad-benchmarks/results/architecture/a6-memory-7444ec77
cp "$m/paired.py" "$d/"
cp target/review/a6-memory/new-time "$d/old-time"
python - "$d" "$m" <<'PY'
import json,sys,hashlib
from pathlib import Path
d,m=map(Path,sys.argv[1:])
if hashlib.sha256((d/'old-time').read_bytes()).hexdigest()!=json.load(open(m/'manifest.json'))['kernel_sha256']['target/review/a6-memory/new-time']:
    print("Local reference binary differs from the published build. Check its source revision and toolchain.")
PY
for name in heap time; do bash "$d/build.sh" "$name" "new-$name"; done
"$d/new-heap" <"$d/edits.jsonl" >"$d/new-heap.jsonl"
