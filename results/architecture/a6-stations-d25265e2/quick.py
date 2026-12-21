from frames import *
from candidates import ids,points
def rim_deltas(text):
    e={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',text,re.M)}
    walls={ids(v)[0] for v in e.values() if v.startswith('SURFACE_OF_LINEAR_EXTRUSION')}
    edge={ids(v)[2] for v in e.values() if v.startswith('EDGE_CURVE')}
    def geom(k):
        p=ids(e[ids(e[k])[0]])[0]
        return (*points(e[p])[:2],float(e[k].rsplit(',',1)[1][:-1]))
    supports=[geom(k) for k in walls if e[k].startswith('CIRCLE')]+[geom(k) for k,v in e.items() if v.startswith('CYLINDRICAL_SURFACE')]
    if not supports:return []
    return [min(math.dist(geom(k),c) for c in supports) for k in sorted(edge) if e[k].startswith('CIRCLE')]
for x,b in zip(programs,rows('before'),strict=True):
    if 'direct' not in b:continue
    raw=export(x)
    rec=dict(id=x['id'],sha=hashlib.sha256(raw.encode()).hexdigest(),size=len(raw),rims=rim_deltas(raw))
    if b['direct']['properties']>1e-8:
        rec['check']=check(x,shape(raw).translate((-x['x'],0.,0.)))
    print(json.dumps(rec),flush=True)
