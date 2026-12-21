set -eu
d=target/review/a6-junction
b=../solidgrad-benchmarks/results/architecture
v=$b/a6-reverse-9d742691
a=$b/a6-reserved-9d742691
python -B "$a/confirm.py" >"$d/confirmation.jsonl"
cmp "$a/first.jsonl" "$d/confirmation.jsonl"
python -B "$v/measure.py" >"$d/measure-dev.jsonl"
python -B "$b/a5-order-f266e8be/wall_order.py" >"$d/wall.jsonl"
python -B - "$d" "$v" <<'PY'
from pathlib import Path
import sys,json
d,v=map(Path,sys.argv[1:])
def rows(f):return list(map(json.loads,f.read_text().splitlines()))
a=rows(d/'measure-dev.jsonl')
b=rows(v/'measure.jsonl')
assert len(a)==len(b)==832
for r,s in zip(a,b):
    for p in r,s:p.pop('microseconds')
    assert r==s
print("Development accuracy unchanged")
wall=rows(d/'wall.jsonl')
print(len(wall),sum(r.get("passed",False) for r in wall))
PY
python -m benchmarks.gradients.architecture >"$d/ordinary.json"
python validation/occt/validate_revolved_solids.py "$d/revolved.json" >"$d/revolved.log" 2>&1
python validation/occt/void_exchange.py >"$d/void.log" 2>&1
tail -1 "$d/void.log"
