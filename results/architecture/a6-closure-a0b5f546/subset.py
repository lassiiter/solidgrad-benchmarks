import json
from pathlib import Path
d=Path(__file__).parent
for r in map(json.loads,open(d/'programs.jsonl')):
    if r['scale']==1 and r['x']==1e5: print(json.dumps(r))
