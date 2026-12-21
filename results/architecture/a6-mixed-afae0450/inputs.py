"""The v1.141 side exits, including exact junctions."""
import sys,json,math
import torch
from validation.adocct import bench
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a5-order-f266e8be')
from wall_order import place_sketch
for angle in (15.,-15.,35.,-35.):
    a=math.radians(angle)
    for k,group in [(.5,'mixed'),(-.5,'mixed'),(1.25,'arc'),(-1.25,'line'),(1.,'junction'),(-1.,'junction')]:
        shift=10-k*abs(math.sin(a))-3*math.cos(a)
        for split in (False,True):
            s=dict(q=[1.,6.],cut=True,angle=angle,shift=shift,split=split)
            for order,p in [('tool',bench.slot_plan(s,pose=True)),('sketch',place_sketch(s))]:
                theta=p.initial_theta(dtype=torch.float64).tolist()
                name=f'{angle:g}_{k:g}_{int(split)}_{order}'
                print(json.dumps(dict(id=name,group=group,k=k,split=split,order=order,spec=json.loads(p.spec_json),theta=theta)))
