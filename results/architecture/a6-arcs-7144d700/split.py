"""Change only the final placement of a native finished cut. Encode the rest as an occurrence."""
from placements import *
from copy import deepcopy
def experiment(x):
    dx=x['x']
    y=dict(id=x['id'])
    for fraction in [0.,.25,.5,.75,1.]:
        t=deepcopy(x)
        t['spec']['nodes'][-1]['x']['value']=dx*fraction
        w=export(t)
        rem=dx-dx*fraction
        assert rem+dx*fraction==dx
        if fraction!=1.:w=place(w,rem,'axis')
        a=shape(w)
        assert a.Solids()[0].location().toTuple()[0]==(rem,0.,0.)
        y[str(fraction)]=dict(valid=a.isValid(),solids=len(a.Solids()),direct=inspect_world(x,a),physical=check(x,a.translate((-dx,0.,0.))))
    return y
if __name__=='__main__':
    for x,_ in inputs():print(json.dumps(experiment(x),allow_nan=False),flush=True)
