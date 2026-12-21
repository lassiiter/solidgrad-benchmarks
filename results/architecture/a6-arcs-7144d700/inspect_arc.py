"""Compare emitted edge support using endpoint identity, retaining complete OCCT measures."""
from closest import *
from OCP.TopExp import TopExp
def trial(x,w):
    a=shape(w)
    b=a.translate((-x['x'],0.,0.))
    ent,ref,pos,faces,edges=parse(w)
    log=[];s=x['scale']
    match={tuple(map(tuple,z[0])): (k,z) for k,z in edges.items()}
    assert len(match)==len(edges)==len(a.Edges())
    for e in a.Edges():
        pair=tuple(cq.Vertex(f(e.wrapped,False)).toTuple() for f in [TopExp.FirstVertex_s,TopExp.LastVertex_s])
        k,(ends,(kind,p,axis,r),c)=match[pair]
        assert kind==('arc' if e.geomType()=='CIRCLE' else 'line')
        item=dict(id=k,kind=kind,ends=pair,length=e.Length(),faces=faces[k])
        if kind=='arc':
            item.update(center=p.tolist(),radius=r,occt=e.radius(),normal=axis[2].tolist(),cc=e.arcCenter().toTuple())
        log.append(item)
    assert len(log)==len(match)
    return dict(id=x['id'],sha=hashlib.sha256(w.encode()).hexdigest(),edges=sorted(log,key=lambda i:i['id']),world=inspect_world(x,a),inv=check(x,b))
if __name__=='__main__':
    for x,b in zip(programs,rows('before'),strict=True):
        if 'direct' not in b:continue
        w=export(x)
        p=sg.Program.from_json(json.dumps(x['spec']))
        for n in (48,128):assert w.encode()==p.capture(x['theta'],n).export_step_bytes()
        if 'emit' in sys.argv:
            print(json.dumps([x['id'],'world',w]))
        elif 'flux' in sys.argv:
            if x['place']=='after':
                v,_=record(x,w)
                print(json.dumps(dict(id=x['id'],**v),allow_nan=False),flush=True)
        else:
            if x['id'] in ['66','122','334'] and 'old' not in sys.argv:(d/(x['id']+'-world.step')).write_text(w)
            print(json.dumps(trial(x,w),allow_nan=False),flush=True)
