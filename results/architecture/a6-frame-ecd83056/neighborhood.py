"""Vary the sign of the offset and reverse the vertical by rigid rotation."""
from placed import *
from copy import deepcopy
from design import const
def cases():
    n=0
    for s,anchor in [(.001,1e5),(1.,1e5),(1.,1e8)]:
        for k in [1,-1]:
            for order in ['before','after']:
                for dx in [-(anchor+1.),anchor-1.]:
                    for turn in [False,True]:
                        row=make(n,s,dx,k,False,'tool',-5e-7,order)
                        if turn:
                            z=row['spec']
                            z['nodes'].append(dict(op='rotate',target=z['output'],x_deg=const(180.),y_deg=const(0.),z_deg=const(0.)))
                            z['output']+=1
                        yield row,turn
                        n+=1
for x,turn in cases():
    s=x['scale'];dx=x['x'];q=x['theta']
    z=dict(id=x['id'],s=s,x=dx,turn=turn,place=x['place'],k=x['k'])
    p=sg.Program.from_json(json.dumps(x['spec']))
    try:
        h=p.capture(q,48)
    except Exception as e:z['build_error']=str(e)
    else:
        try:
            raw=p.export_step_bytes(q)
            z['same']=raw==h.export_step_bytes()==p.capture(q,128).export_step_bytes()
            path=d/'neighbor.step'
            path.write_bytes(raw)
            a=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
            b=a.translate((-dx,0.,0.))
            m=measure(b)
            props=np.array(m['values'])/np.array([s**i for i in [3,4,4,4]+[5]*6])
            if turn:props*=[1,1,-1,-1,1,1,1,-1,-1,1]
            bounds=[0,-15,-10,20,0,0] if turn else [0,0,0,20,15,10]
            ref=np.array(refs[tuple(q)]['values'])
            z.update(valid=a.isValid(),solids=len(a.Solids()),faces=len(a.Faces()),bounds=error(np.array(m['bounds'])/s,bounds),volume=error(props[0],ref[0]),properties=error(props,ref),values=props.tolist())
        except Exception as e:z['export_error']=str(e)
    print(json.dumps(z),flush=True)
