"""Replay the same measurement code for junction inputs and external controls."""
import json, sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
import measure
d=Path(__file__).parent
measure.refs={tuple(r['theta']):r for r in map(json.loads,open(d/'control.jsonl'))}
with TemporaryDirectory() as folder:
    for row in map(json.loads,open(d/'input.jsonl')):
        for n in (48,128):
            result=measure.trial(measure.run,row,n,Path(folder)/'slot.step')
            print(json.dumps(dict(id=row['id'],n=n,**result),allow_nan=False),flush=True)
