"""Diagnostic only. Compare the short transverse chords with the intersection of their two supports."""
from trace import *
from closest import record
def replace_chords(w):
    ent,ref,pos,faces,edges=parse(w)
    extra=[];log=[]
    def emit(body):
        i=max(ent)+len(extra)+1;extra.append(f"#{i} = {body};\n")
        return '#'+str(i)
    def xyz(a,key='DIRECTION'):return emit(key+"('', ("+', '.join(f'{v:.16E}' for v in a)+'))')
    for e,(ends,(kind,p,axes,r),c) in edges.items():
        if kind!='line':continue
        for i,s,sense in faces[e]:
            if ent[s].startswith('PLANE'):continue
            if ent[s].startswith('SURFACE_OF_LINEAR_EXTRUSION'):
                h,v=ref(s)
                if not ent[h].startswith('CIRCLE'):continue
            else:h=s
            O,R=pos(ref(h)[0]);n=R[2]
            if abs(axes@n)>1e-10:continue
            assert any(ent[sf].startswith('PLANE') for _,sf,_ in faces[e])
            center=O+n*(n@(ends[0]-O))
            u,v=ends-center
            radius=float(ent[h].split(',')[-1][:-1])
            assert u@v>0
            sign=np.sign(np.cross(u,v)@n)
            assert sign
            a=xyz(center,'CARTESIAN_POINT');b=xyz(n*sign);g=xyz(unit(u))
            loc=emit(f"AXIS2_PLACEMENT_3D('',{a},{b},{g})")
            circle=emit(f"CIRCLE('',{loc},{radius:.16E})")
            w=w.replace(f'#{e} = '+ent[e],f'#{e} = '+ent[e].replace(f'#{c},',circle+','))
            log.append(dict(edge=e,radius=radius,length=r,gap=max(abs(np.linalg.norm(y)-radius) for y in [u,v]),sag=radius*(1-math.cos(math.atan2(np.linalg.norm(np.cross(u,v)),u@v)/2))))
    return w.replace('ENDSEC;\nEND-ISO',''.join(extra)+'ENDSEC;\nEND-ISO'),log
if __name__=='__main__':
    for x,z in inputs():
        w,log=replace_chords(z['world'])
        if not log:continue
        rec=dict(id=x['id'],log=log)
        try:
            rec['check']=test(x,w)
            if rec['check']['valid']:
                rec['result'],_=record(x,w)
        except Exception as exc:rec['error']=repr(exc)
        print(json.dumps(rec),flush=True)
