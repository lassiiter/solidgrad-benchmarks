from placed import *
from decimal import Decimal
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def points(e):
    return [float(v) for v in e.split('(')[-1].split(')')[0].split(',')]
def refs(e):return list(map(int,re.findall('#([0-9]+)',e)))
def replace(raw,dx,fix,shift):
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',raw,re.M)}
    walls=[]
    caps=[]
    for i,e in entries.items():
        if e.startswith('CIRCLE') or e.startswith('CYLINDRICAL_SURFACE'):
            a=refs(entries[refs(e)[0]])[0]
            x,y,z=points(entries[a])
            r=float(e.rsplit(',',1)[1][:-1])
            (walls if z<0 or e.startswith('CYLINDRICAL') else caps).append((x,y,z,r,i,a))
    dc=[]
    for x,y,z,r,i,a in caps:
        u,v,w,R,j,b=min(walls,key=lambda p:math.hypot(p[0]-x,p[1]-y))
        dc.append([x-u,y-v,r-R])
        if fix:
            raw=raw.replace(f'#{a} = '+entries[a],f"#{a} = CARTESIAN_POINT('', ({u:.15E}, {v:.15E}, {z:.15E}))")
            raw=raw.replace(f'#{i} = '+entries[i],f"#{i} = CIRCLE('', #{refs(entries[i])[0]}, {R:.15E})")
    if shift:
        def origin(m):
            coord=Decimal(m[2])-Decimal(dx)
            return m[1]+format(coord,'.20E')+','
        raw,n=re.subn(r"(CARTESIAN_POINT\('', *\()([-+0-9.E]+),",origin,raw)
        assert n==raw.count('CARTESIAN_POINT(') and n>0
    return raw,dc
def safe(fn):
    try:return fn()
    except Exception as e:return dict(error=str(e))
def run(x):
    i=x['id'];dx=x['x'];s=x['scale']
    local=make(i,s,0.,x['k'],x['split'],x['order'],x['delta'],'before')
    local['theta']=x['theta']
    raw=export(x)
    y=dict(id=i,place=x['place'],dx=dx,scale=s)
    for f,h,name in [(0,0,'baseline'),(1,0,'wall'),(1,1,'shift_wall'),(0,1,'shift')]:
        r,dc=replace(raw,dx,f,h)
        y['fit']=dc
        y[name]=safe(lambda:compare(x,r,0 if h else dx))
    try:r=export(local)
    except Exception as e:return dict(**y,local_error=str(e))
    y['local']=compare(x,r,0.)
    for mode in ['axis','mapped','assembly']:
        if mode!='axis' and i not in ['66','336','41']:continue
        r1=place(r,dx,mode)
        y[mode]=safe(lambda:compare(x,r1,dx))
        # Expose the reader placement independent of the copy-to-world route
        a=cq.importers.importStep(str(d/'probe.step')).val().Solids()[0]
        assert a.location().toTuple()==((float(dx),0.,0.),(0.,0.,0.))
        y[mode]['unplaced']=measure(a.located(cq.Location()))['values']
    return y
if __name__=='__main__':
    for x,b in zip(programs,rows('before')):
        if b.get('direct',{}).get('properties',0)>1e-8:
            print(json.dumps(run(x)),flush=True)
