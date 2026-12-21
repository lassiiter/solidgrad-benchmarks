"""Hold the shape, cut order, and dimensional reference fixed across placement diagnostics."""
from placed import *
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
import hashlib
def shape(raw):
    path=d/('local-inspect-'+str(__import__('os').getpid())+'.step')
    path.write_text(raw)
    return cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
def check(x,a,eps=1e-14,center=False):
    s=x['scale']
    ref=np.array(refs[tuple(x['theta'])]['values'])
    off=np.array([10.,7.5,5.])*s if center else np.zeros(3)
    if center:a=a.translate(tuple(-off))
    g=GProp_GProps()
    if eps:BRepGProp.VolumeProperties_s(a.wrapped,g,eps)
    else:BRepGProp.VolumeProperties_s(a.wrapped,g)
    v=g.Mass()
    m=g.MatrixOfInertia()
    vals=np.array([v]+[v*(u+o) for u,o in zip(g.CentreOfMass().Coord(),off)]+[m.Value(i,j) for i,j in [(1,1),(2,2),(3,3),(1,2),(1,3),(2,3)]])
    norm=vals/np.array([s**i for i in [3,4,4,4]+[5]*6])
    err=abs(norm-ref)/np.maximum(1,abs(ref))
    return dict(peak=max(err),errors=err.tolist(),valid=a.isValid(),solids=len(a.Solids()))
def shift(raw,dx):
    def transform(m):
        xyz=m[2].split(',')
        if len(xyz)==3:xyz[0]=format(float(xyz[0])+dx,'.16E')
        return m[1]+','.join(xyz)+')'
    return re.sub(r"(CARTESIAN_POINT\('', *\()([^)]+)\)",transform,raw)
def nearest(a,b,s):
    xyz=lambda z: np.array([v.toTuple() for v in z.Vertices()])
    A,B=xyz(a),xyz(b)
    delta=np.linalg.norm(A[:,None]-B,axis=2)
    return max(delta.min(0).max(),delta.min(1).max())/s
def run(x,v,b):
    dx=x['x'];s=x['scale'];i=x['id']
    raw=export(x)
    a=shape(raw)
    local=a.translate((-dx,0.,0.))
    y=dict(id=i,world=check(x,local))
    assert y['world']['peak']==b['direct']['properties'],(i,y,b['direct'])
    if y['world']['peak']<=1e-8:return y
    assert x['place']=='after'
    raw0=export(v)
    a0=shape(raw0)
    y['local']=check(x,a0)
    y['centered']=check(x,local,center=True)
    y['epsilon']={str(h):check(x,local,h) for h in [None,1e-8,1e-10,1e-12]}
    # Move the same already-imported local solid physically, then move it back.
    y['copy']=check(x,a0.translate((dx,0.,0.)).translate((-dx,0.,0.)))
    # Move the points in the local STEP file into the actual pose before reading.
    y['move_text']=check(x,shape(shift(raw0,dx)).translate((-dx,0.,0.)))
    y['undo_text']=check(x,shape(shift(raw,-dx)))
    y['nearest']=nearest(local,a0,s)
    placed=shape(place(raw0,dx,'axis'))
    assert placed.Solids()[0].location().toTuple()[0]==(dx,0.,0.)
    y['placed']=check(x,placed.translate((-dx,0.,0.)))
    y['unplaced']=check(x,placed.Solids()[0].located(cq.Location()))
    y['move_location']=check(x,placed.moved(cq.Location(cq.Vector(-dx,0.,0.))))
    if i in ('66','336'):
        (d/(i+'-world.step')).write_text(raw)
        (d/(i+'-local.step')).write_text(raw0)
    return y
if __name__=='__main__':
    for x,v,b in zip(programs,rows('local'),rows('before'),strict=True):
        if 'direct' in b:print(json.dumps(run(x,v,b)),flush=True)
