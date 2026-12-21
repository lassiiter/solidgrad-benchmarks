from design import *
for x in map(json.loads,open(d/'programs.jsonl')):
    if x['place']=='after':
        # Remove only the final rigid translation, without re-evaluating inputs.
        spec=x['spec']
        node=spec['nodes'].pop()
        assert node==translate(spec['output']-1,x['x'])
        spec['output']=node['target']
        v=dict(x,x=0.)
    else:
        v=make(x['id'],x['scale'],0.,x['k'],x['split'],x['order'],x['delta'],'before')
        v['theta']=x['theta']
    print(json.dumps(v))
