"""Perturb parameter curves only to distinguish reproducible effects from explicit curve presence."""
from trace import *
from closest import inspect
def probe(x,w):
    rec=dict(id=x['id'])
    ent,ref,pos,faces,edges=parse(w)
    rail=[];circles=[];chords=[]
    for e,(ends,(kind,p,axis,r),cid) in edges.items():
        for _,s,_ in faces[e]:
            if ent[s].startswith('PLANE'):
                if kind=='arc':
                    _,R=pos(ref(s)[0])
                    circles.append(float(R[2]@axis[2]))
                continue
            if ent[s].startswith('SURFACE_OF_LINEAR_EXTRUSION'):
                h,v=ref(s)
                if not ent[h].startswith('CIRCLE'):continue
            else:h=s
            center,R=pos(ref(h)[0]);radius=float(ent[h].split(',')[-1][:-1])
            if kind=='line':
                delta=R@(ends[1]-ends[0])
                if abs(axis@R[2])>.9999999:rail.append(dict(edge=e,lateral=math.hypot(*delta[:2])/x['scale']))
                else:
                    # Exact minimum distance from chord midpoint to the complete supporting cylinder.
                    # Recenter before averaging to avoid further rounding at the world offset.
                    u=R@((ends-center).mean(0))
                    chords.append(dict(edge=e,midpoint=abs(math.hypot(*u[:2])-radius)/x['scale']))
    rec.update(rails=rail,chords=chords,circles=circles)
    if x['id'] in selected:
        for m in ['plane','rail','rim']:
            for factor in [0,1]:
                # LINE rails use radians, the other displacements are in mm.
                delta=factor*(3e-8 if m=='rail' else 3e-8*x['scale'])
                raw=traces(w,m,delta)
                a=shape(raw).translate((-x['x'],0.,0.))
                try:
                    v=inspect(x,raw,a)
                    rec[m+str(factor)]=dict(shift=delta,valid=a.isValid(),peak=check(x,a)['peak'],uses=hashlib.sha256(json.dumps(v['edges']).encode()).hexdigest(),gap=max(max(e['ends']) for e in v['edges']))
                except Exception as error:rec[m+str(factor)]=dict(error=repr(error))
    return rec
if __name__=='__main__':
    for x,z in inputs():print(json.dumps(probe(x,z['world'])),flush=True)
