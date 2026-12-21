from tests.geometry.test_slot_moments import profile
from validation.adocct import bench
import torch, itertools, json


def emit(tag,p,cut,split):
    print(json.dumps(dict(tag=tag,spec=json.loads(p.spec_json),theta=p.initial_theta(dtype=torch.float64).tolist(),cut=cut,split=split)))


for c in bench.cases():
    if c['family']=='inertia':
        emit(c['id'],bench.program(c)[0],c['spec']['cut'],c['spec']['split'])
for i,(split,slope,place) in enumerate(itertools.product([False,True], [-.13,.12], [False,True])):
    emit(f'taper-{i}',profile(slope,split,True,place_sketch=place),True,split)
