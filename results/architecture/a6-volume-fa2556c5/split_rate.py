"""Locate the largest material velocity mismatch on the constant-layout comparisons."""
from rates import *
for x,a,b in zip(programs,rows('old-native'),rows('after-native'),strict=True):
    if 'body' in a or 'body' not in b:continue
    i=int(x['id'])
    for y in [x,rows('local')[i],programs[i+1]]:
        p=sg.Program.from_json(json.dumps(y['spec']))
        s=y['scale'];t=np.array(y['theta'])
        for n in [48,128]:
            h=p.capture(t.tolist(),n)
            v=(coords(h.vertices_f64_bytes())-[y['x'],0.,0.])/s
            j=coords(h.forward_velocities_bytes(2))/s
            for dt in [1e-4,1e-5]:
                def test():
                    xs=[(t+np.eye(4)[2]*dt*k).tolist() for k in [1,-1]]
                    caps=[p.capture(u,n) for u in xs]
                    if not all(h.same_mesh_layout(c) for c in caps):return dict(layout=False)
                    a,b=[coords(c.vertices_f64_bytes()) for c in caps]
                    fresh=(a-b)/(2*dt*s)
                    ids=np.where(np.max(abs(fresh-j),axis=1)>0.005)[0]
                    return dict(layout=True,err=error(j,fresh),outliers=[dict(i=int(k),pos=v[k].tolist(),jvp=j[k].tolist(),fresh=fresh[k].tolist()) for k in ids])
                print(json.dumps(dict(id=i,n=n,place=y['place'],x=y['x'],dt=dt,**trial(test)),allow_nan=False))
