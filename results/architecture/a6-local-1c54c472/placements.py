from geometry import *
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def inspect_world(x,a):
    g=GProp_GProps()
    BRepGProp.VolumeProperties_s(a.wrapped,g,1e-14)
    v=g.Mass();m=g.MatrixOfInertia()
    s=x['scale']
    val=[v]+[v*u for u in g.CentreOfMass().Coord()]+[m.Value(i,j) for i,j in [(1,1),(2,2),(3,3),(1,2),(1,3),(2,3)]]
    ref=np.array(refs[tuple(x['theta'])]['values'])
    ref[1]+=ref[0]*(x['x']/s)
    err=abs(np.array(val)/np.array([s**i for i in [3,4,4,4]+[5]*6])-ref)/np.maximum(1,abs(ref))
    return dict(errors=err.tolist(),peak=max(err),solids=len(a.Solids()),shells=len(a.Shells()),valid=a.isValid())
def xyz(a):
    return [p.toTuple() for p in a.Vertices()]
def run(x,items):
    dx=x['x'];s=x['scale'];i=x['id']
    start=shape(items['local'])
    home=extract(start)
    def diff(a,dx=0.):return compare(home,extract(a),s,dx)
    rec=dict(id=i,x=dx,scale=s,local=check(x,start))
    forward=start.translate((dx,0.,0.))
    back=forward.translate((-dx,0.,0.))
    rec.update(copy=check(x,back),forward=diff(forward,dx),back=diff(back))
    for mode in ['world','axis','assembly','mapped']:
        raw=items[mode]
        a=shape(raw)
        solid,=a.Solids()
        loc=solid.location()
        assert loc.toTuple()[0]==((0. if mode=='world' else dx),0.,0.)
        b=a.translate((-dx,0.,0.))
        p=b.Solids()[0]
        z=dict(world=inspect_world(x,a),phys=check(x,b),location=loc.toTuple(),copy_pose=p.location().toTuple(),partner=solid.wrapped.IsPartner(p.wrapped),sha=hashlib.sha256(raw.encode()).hexdigest())
        if mode=='world':
            rec.update(world_geometry=diff(a,dx),inverse_geometry=diff(b),world_kinds={k:len(v) for k,v in extract(a).items()},local_kinds={k:len(v) for k,v in home.items()})
        else:
            leaf=solid.moved(loc.inverse)
            compound=a.moved(loc.inverse)
            inverse=compound.Solids()[0]
            z.update(leaf=check(x,leaf),compound=check(x,compound),unpacked=check(x,inverse),
                same=home==extract(leaf)==extract(inverse),inverse_partner=solid.wrapped.IsPartner(leaf.wrapped),
                vertex=diff(a,dx)['vertex'])
            if mode=='axis':
                rec.update(placed=diff(a,dx),moved=diff(b),underlying=diff(p.located(cq.Location()),-dx),compound_geometry=diff(compound))
        rec[mode]=z
        if i in ('66','336') and mode in ('axis','world','assembly'):
            (d/(i+'-'+mode+'.step')).write_text(raw)
    if i in ('66','336'):
        (d/(i+'-local.step')).write_text(items['local'])
        (d/(i+'-geometry.json')).write_text(json.dumps(dict(home=home,forward=extract(forward),back=extract(back),world=extract(shape(items['world'])),axisPhysical=extract(shape(items['axis']).translate((-dx,0.,0.)))),indent=2)+'\n')
    return rec
if __name__=='__main__':
    for x,items in inputs():
        print(json.dumps(run(x,items),allow_nan=False),flush=True)
