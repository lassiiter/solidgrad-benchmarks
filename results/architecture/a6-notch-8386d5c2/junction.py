"""Turn the tool while keeping the right circle fixed in x."""
import json
import math
import sys
from pathlib import Path
from validation.adocct import bench
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a5-order-f266e8be')
from wall_order import place_sketch
import torch

for penetration in [0.1,0.0001]:
    d = 1-penetration
    for gap in [-2e-6, -5e-7, 0.,5e-7, 2e-6]:
        angle=math.acos(d-gap)
        for split in (False,True):
            s=dict(q=[1.,6.],cut=True,split=split,angle=math.degrees(angle),shift=10-d-3*math.cos(angle))
            for order in ('tool','sketch'):
                p=place_sketch(s) if order=='sketch' else bench.slot_plan(s,pose=True)
                t=p.initial_theta(dtype=torch.float64)
                r=dict(spec=s,order=order,penetration=penetration,gap=gap,built=False)
                try:
                    h=p.capture(t,circle_segments=48)
                    r.update(built=True,volume=h.plate_moments()[0],dx=h.plate_moments_jacobian()[3][0])
                except Exception as e:
                    r['failure']=repr(e)[:250]
                print(json.dumps(r,allow_nan=False),flush=True)
