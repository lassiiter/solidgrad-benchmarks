import json, subprocess, sys
from pathlib import Path
d=Path(__file__).parent
rows=(d/'edits.jsonl').read_bytes().splitlines(keepends=True)
for run,order in enumerate([['old','new'],['new','old']]):
    dest={tag:[] for tag in order}
    for i in range(0,len(rows),6):
        group=b''.join(rows[i:i+6])
        for tag in (order[::-1] if i//6%2 else order):
            dest[tag].append(subprocess.check_output([str(d/(tag+'-time'))],input=group))
    for tag,blocks in dest.items():
        (d/(tag+'-run'+str(run)+'.jsonl')).write_bytes(b''.join(blocks))
