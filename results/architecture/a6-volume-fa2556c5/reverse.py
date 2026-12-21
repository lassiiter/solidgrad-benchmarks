"""Keep the same normalized gap and perturb only origin, placement order and scale."""
from rates import *
from design import make
def probe(x):
    s=x['scale']
    p=sg.Program.from_json(json.dumps(x['spec']))
    h=p.capture(x['theta'],48)
    y=h.plate_inertia_jacobian()
    return dict(stats=trial(h.analytical_seeding_stats),signed=trial(lambda:error(np.array(h.plate_inertia_pullback(load.tolist()))*np.array([s,s,1.,s])/s**5,(np.array(y)@load)*np.array([s,s,1.,s])/s**5)))
for x,a,b in zip(programs,rows('old-native'),rows('after-native'),strict=True):
    if 'body' in a or 'body' not in b:continue
    for s in [.001,1.]:
        for f in [0.,100.,1e4,1e6,1e7,1e8]:
            for order in ['before','after']:
                y=make(x['id'],s,s*f,x['k'],x['split'],'tool',s*x['delta']/x['scale'],order)
                print(json.dumps(dict(id=x['id'],scale=s,radii=f,order=order,**trial(probe,y)),allow_nan=False),flush=True)
