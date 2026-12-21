"""Integer determinants on the exact dyadic coordinates consumed by validation."""
from pathlib import Path
import json,collections,sys
d=Path(__file__).parent
def mesh(line):
    _,key,v,z=line.split(' ',3)
    a,b=z.strip().split('] [')
    xyz=json.loads(a+']')
    faces=json.loads('['+b)
    # f32 -> f64 -> roundtripping decimal. Convert to common binary units.
    m=max(x.as_integer_ratio()[1] for x in xyz)
    ps=list(zip(*[iter(int(x*m) for x in xyz)]*3))
    anchor=ps[0]
    def det(a,b,c):
        return a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0])
    near=[tuple(x-y for x,y in zip(p,anchor)) for p in ps]
    local=world=degenerate=away=0
    edges=collections.Counter()
    for i,j,k in zip(*[iter(faces)]*3):
        world+=det(ps[i],ps[j],ps[k])
        local+=det(near[i],near[j],near[k])
        for x,y in [(i,j),(j,k),(k,i)]:edges[ps[x],ps[y]]+=1
        a,b,c=[near[u] for u in (i,j,k)]
        r,s=[[x-y for x,y in zip(q,a)] for q in (b,c)]
        normal=[r[h-2]*s[h-1]-s[h-2]*r[h-1] for h in range(3)]
        degenerate+=not any(normal)
        if len(set(p[2] for p in (a,b,c)))==1 and normal[2]:
            away+=int((a[2]+anchor[2] >0)!=(normal[2]>0))
    unpaired=sum(max(0,k-edges[b,a]) for (a,b),k in edges.items())
    return key,dict(native=float(v),world=world/(6*m**3),local=local/(6*m**3),exact_equal=world==local,
        triangles=len(faces)//3,unpaired=unpaired,degenerate=degenerate,x_count=len(set(p[0] for p in ps)),cap_wrong=away)
def records():
    batch=None
    for line in sys.stdin:
        k,*args=line.split()
        if k=='row':
            if batch:yield batch
            batch={'id':args[0],'history':{},'raw':{}}
            row=batch['history']
        elif k=='raw':row=batch['raw']
        elif k=='mesh':
            name,result=mesh(line)
            row[name]=result
        elif k=='general':
            row.update(paired=args[0]=='true',faces=int(args[1]),inverted=args[2]=='true',flagged=args[3:]!=['false','false'])
        elif k=='turn':row['errors']=list(map(float,args))
        elif k=='decline':row[k]=int(args[0])
        elif k in ['assemble','notch']:row[k]=True
        else:raise ValueError(k)
    yield batch
for r in records():
    assert r['history']==r['raw']
    del r['raw']
    print(json.dumps(dict(id=r['id'],**r['history'])))
