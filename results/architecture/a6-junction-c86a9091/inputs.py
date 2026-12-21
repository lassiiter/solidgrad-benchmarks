import json, sys, torch
from validation.adocct import bench
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a5-order-f266e8be')
from wall_order import place_sketch
for i,line in enumerate(sys.stdin):
    row=json.loads(line)
    s=row['spec']
    p=place_sketch(s) if row['order']=='sketch' else bench.slot_plan(s,pose=True)
    print(json.dumps(dict(id=f'junction-{i}',spec=json.loads(p.spec_json),theta=p.initial_theta(dtype=torch.float64).tolist(),gap=row['gap'],split=s['split'],order=row['order'],penetration=row['penetration'])))
