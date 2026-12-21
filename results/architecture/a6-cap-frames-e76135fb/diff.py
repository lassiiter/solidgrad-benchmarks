"""Hash complete file and the stream with only plane X directions factored out."""
import hashlib,re,json
from pathlib import Path
from solidgrad import _solidgrad as sg
d=Path(__file__).parent
def digest(a):return hashlib.sha256(a).hexdigest()
def ids(s):return list(map(int,re.findall(r'#(\d+)',s)))
for x,b in zip(*[map(json.loads,open(d/(f+'.jsonl'))) for f in ('programs','before')],strict=True):
    if 'direct' not in b:continue
    p=sg.Program.from_json(json.dumps(x['spec']))
    raw=p.export_step_bytes(x['theta'])
    for g in (48,128):assert p.capture(x['theta'],g).export_step_bytes()==raw
    text=raw.decode()
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',text,re.M)}
    directions={}
    for e in entries.values():
        if not e.startswith('PLANE'):continue
        origin,n,u=ids(entries[ids(e)[0]])
        assert entries[u].startswith('DIRECTION(')
        assert sum(ids(i).count(u) for i in entries.values())==1
        directions[u]=[entries[n],entries[u]]
    rest=re.sub(r'^#(\d+) = (.*);',lambda m:'#'+m[1]+' = PLANE_X;' if int(m[1]) in directions else m[0],text,flags=re.M)
    print(json.dumps(dict(id=x['id'],file=digest(raw),other=digest(rest.encode()),frames=directions)),flush=True)
