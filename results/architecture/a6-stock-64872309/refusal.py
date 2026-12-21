"""Counterexamples for ancestry, retention and through extent."""
from study import *
_,case,_=next(variants())
for k in ['stock_turn','lost_capture','blind','above','retained']:
    y=deepcopy(case)
    ns=y['spec']['nodes']
    if k=='stock_turn':
        ns.insert(8,dict(op='rotate',target=7,x_deg=const(0.),y_deg=const(0.),z_deg=const(0.)))
        ns[9]['a']=8
        ns[10]['target']=9
        ns[11]['target']=10
        y['spec']['output']=11
    elif k=='blind':y['theta'][9]=-1.5
    elif k=='above':y['theta'][9]=30.
    p=sg.Program.from_json(json.dumps(y['spec']))
    def check():
        h=p.capture(y['theta'],48,2,None,k!='lost_capture')
        return dict(inertia=trial(h.plate_inertia),weighted=trial(h.plate_inertia_pullback,load.tolist()),zero=trial(h.plate_inertia_pullback,[0.]*6))
    print(json.dumps(dict(case=k,**trial(check))))
