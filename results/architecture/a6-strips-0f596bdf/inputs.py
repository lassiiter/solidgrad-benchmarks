"""Expand the original 32 endpoint controls by the exact v1.143 offsets."""
from pathlib import Path
import json,gzip
b=Path('../solidgrad-benchmarks/results/architecture')
initial={r['id']:r for r in map(json.loads,gzip.open(b/'a6-mixed-afae0450/input.jsonl.gz'))}
for c in map(json.loads,gzip.open(b/'a6-support-f9581d7a/band.jsonl.gz')):
    x=initial[c['id']].copy()
    x['theta']=x['theta'].copy()
    x['theta'][3]+=c['delta']
    x['delta']=c['delta']
    x['id']+='_'+str(c['delta'])
    print(json.dumps(x))
