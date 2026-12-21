"""Independent area of the small right wall, computed before rigid placement."""
from pathlib import Path
import gzip,json
import mpmath as mp
d=Path(__file__).parent
def read(f):
    p=d/(f+'.jsonl')
    with p.open() if p.exists() else gzip.open(str(p)+'.gz','rt') as a:
        return list(map(json.loads,a))
mp.mp.dps=65
cases=read('programs')
def reference(i):
    row=cases[int(i)]
    r,span,deg,shift=map(mp.mpf,row['theta'])
    a=deg*mp.pi/180
    s=mp.mpf(row['scale'])
    # The slot tangent and the transverse root have these polar angles
    # from the wall normal (upper or lower branch by k).
    tangent=mp.acos(row['k']*mp.sin(a))
    root=mp.acos((10*s-shift-span/2*mp.cos(a))/r)
    assert tangent>root
    return float((tangent-root)*r*(10*s))
for name in ('surface','frame'):
    for x in read(name):
        ref=reference(x['id'])
        print(json.dumps(dict(series=name,id=x['id'],angle=x.get('angle'),valid=x.get('valid'),area=ref,relative=abs(x['area']/ref-1) if 'area' in x else None)))
