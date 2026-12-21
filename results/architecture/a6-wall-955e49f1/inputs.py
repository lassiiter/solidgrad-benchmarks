"""All wall programs in historical order followed by adjacent rotations."""
import json
import math
from pathlib import Path
import sys
import torch
from validation.adocct import bench

sys.path.insert(0, str(Path('../solidgrad-benchmarks/results/architecture/a5-order-f266e8be')))
from wall_order import place_sketch


def emit(name, s):
    for order, p in [('tool', bench.slot_plan(s, pose=True)), ('sketch', place_sketch(s))]:
        theta = p.initial_theta(dtype=torch.float64).tolist()
        print(json.dumps(dict(id=f"{name}-{order}", spec=json.loads(p.spec_json), theta=theta)))


for c in bench.cases():
    if c['family'] == 'wall':
        emit(c['id'], c['spec'])

for split in (False, True):
    for angle in (-25., -5., 5., 25.):
        for g in (.1, -.0001, -.1):
            r, span = 1., 6.
            shift = 10.-r-g-span/2*math.cos(math.radians(angle))
            emit(f"edit-{int(split)}-{angle}-{g}",
                 dict(q=[r, span], cut=True, angle=angle, shift=shift, split=split))
