set -eu
t=target/review/a6-closure
# Interleave previous and current release programs in the same batches.
python - "$t" <<'PY'
import subprocess,sys
from pathlib import Path
d=Path(sys.argv[1])
rows=(d/'cost.jsonl').read_bytes().splitlines(keepends=True)
for p in ['base','after']:
    with open(d/(p+'-heap.jsonl'),'wb') as out:subprocess.run([d/(p+'-heap')],input=b''.join(rows),stdout=out,check=True)
out={'base':[],'after':[]}
for k in range(0,len(rows),4):
    batch=b''.join(rows[k:k+4])
    for tag in (list(out) if k%8==0 else reversed(out)):
        out[tag].append(subprocess.check_output([d/(tag+'-time')],input=batch))
for k,blocks in out.items():(d/(k+'-time.jsonl')).write_bytes(b''.join(blocks))
PY
