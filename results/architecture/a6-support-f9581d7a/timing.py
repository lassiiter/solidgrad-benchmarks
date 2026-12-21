"""Record the two wall-clock assertions from the existing mixed-feature test."""
import runpy, sys, json
from pathlib import Path
from statistics import median
from solidgrad import _solidgrad as sg
import solidgrad
d=Path('tests/differentiation/test_gradcheck.py')
f=runpy.run_path(str(d))['test_sprint4a_sketch_arcs_holes_selective_fillets_patterns_frames']
samples=[]
def trace(frame,event,arg):
    if frame.f_code is f.__code__ and event=='return':
        samples.append([frame.f_locals[k].backward_timing_ms['synthesis_ms'] for k in ('meta3','meta4')])
sys.setprofile(trace)
try:
    for _ in range(10):f()
finally:
    sys.setprofile(None)
print(json.dumps(dict(samples_ms=samples,median_ms=list(map(median,zip(*samples))),limits_ms=[15,10]),indent=2))
