"""Repeat independent OCCT construction in larger coordinates to test absolute tolerance effects."""
import sys,json
from pathlib import Path
import cadquery as cq
sys.path.insert(0,'../solidgrad-benchmarks/results/architecture/a6-notch-8386d5c2')
from measure import measure,error,trial
def compare(x,s):
    radius,span,angle,shift=x['theta']
    r,a=radius*s,span*s/2
    tool=(cq.Workplane('XY').moveTo(-a,-r).lineTo(a,-r)
          .threePointArc((a+r,0.),(a,r)).lineTo(-a,r)
          .threePointArc((-a-r,0.),(-a,-r)).close().extrude(12.*s).val()
          .rotate((0.,0.,0.),(0.,0.,1.),angle).translate(((10.+shift)*s,7.5*s,-s)))
    solid=cq.Solid.makeBox(20*s,15*s,10*s).cut(tool)
    ref=measure(solid)
    vals=[v/s**k for v,k in zip(ref['values'],[3,4,4,4]+[5]*6)]
    return dict(valid=ref['valid'],solids=ref['solids'],faces=len(solid.Faces()),values=error(vals,x['values']))
for x in map(json.loads,open(Path(__file__).with_name('control.jsonl'))):
    print(json.dumps(dict(theta=x['theta'],large=trial(compare,x,1000.)),allow_nan=False))
