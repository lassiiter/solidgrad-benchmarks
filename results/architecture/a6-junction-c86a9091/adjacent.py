"""Vary radius, span, sign of rotation, exit direction and final 3-D pose."""
from pathlib import Path
import json, math, random, sys, tempfile
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from neighbors import evaluate

rng=random.Random(138014)
with tempfile.TemporaryDirectory() as folder:
    for side,axis in enumerate([[1,0],[0,1],[-1,0],[0,-1]]):
        for sign in [-1.,1.]:
            for gap in [-2e-6,-5e-7,0.,5e-7,2e-6]:
                r=rng.uniform(.75,1.6)
                span=rng.uniform(3.,6.5)
                penetration=r*10**rng.uniform(-4.,-1.)
                turn=sign*math.acos((r-penetration-gap)/r)
                offset=(10. if axis[0] else 7.5)-r-span/2*math.cos(turn)+penetration
                s=dict(axis=axis,r=r,span=span,angle=90.*side+math.degrees(turn),offset=offset,split=True)
                try:
                    out=evaluate(s,Path(folder)/'shape.step')
                except Exception as e:
                    out=dict(failure=repr(e)[:320])
                print(json.dumps(dict(spec=s,gap=gap,**out),allow_nan=False),flush=True)
