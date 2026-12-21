"""Diagnostic STEP exporter for the single-wire straight and circular trims of the panel."""
from flux import *
from diagnose import points, refs as ids
from collections import defaultdict, Counter
def unit(v):return v/np.linalg.norm(v)
def parse(raw):
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',raw,re.M)}
    def ref(i):return ids(entries[i])
    def pt(i):return np.array(points(entries[i]))
    def pos(i):
        p,n,x=map(pt,ref(i))
        n=unit(n);y=unit(np.cross(n,x));return p,np.array([np.cross(y,n),y,n])
    faces=defaultdict(list)
    edges={}
    for i,e in entries.items():
        if e.startswith('ADVANCED_FACE'):
            b,s=ref(i)
            for o in ref(ref(b)[0]):
                edge,=ref(o)
                faces[edge].append((i,s,1 if entries[o].endswith('.T.)') else -1))
        if e.startswith('EDGE_CURVE'):
            assert e.endswith('.T.)')
            a,b,c=ref(i)
            if entries[c].startswith('SURFACE_CURVE'):c=ref(c)[0]
            ends=np.array([pt(ref(v)[0]) for v in (a,b)])
            if entries[c].startswith('LINE'):
                p,v=ref(c)
                curve=('line',pt(p),unit(pt(ref(v)[0])),float(entries[v].split(',')[-1][:-1]))
            else:
                assert entries[c].startswith('CIRCLE')
                curve=('arc',*pos(ref(c)[0]),float(entries[c].split(',')[-1][:-1]))
            edges[i]=ends,curve,c
    return entries,ref,pos,faces,edges
def traces(raw,mode,shift=0.):
    if mode=='base':return raw
    ent,ref,pos,faces,edges=parse(raw)
    extra=[]
    offset=max(ent)+1
    def emit(body):
        k=offset+len(extra);extra.append(f'#{k} = {body};\n')
        return '#'+str(k)
    def xy(p,name='CARTESIAN_POINT'):return emit(f"{name}('', ({p[0]:.16E},{p[1]:.16E}))")
    def line(p,vec):
        a=xy(p);b=xy(unit(np.array(vec)),'DIRECTION')
        v=emit(f"VECTOR('',{b},1.)")
        return emit(f"LINE('',{a},{v})")
    ctx=emit("( GEOMETRIC_REPRESENTATION_CONTEXT(2) PARAMETRIC_REPRESENTATION_CONTEXT() REPRESENTATION_CONTEXT('2D SPACE','') )")
    for e,(ends,(kind,p,axes,r),c) in edges.items():
        pcs=[]
        for i,s,sense in faces[e]:
            if ent[s].startswith('PLANE'):
                if mode not in ('both','plane'):continue
                O,R=pos(ref(s)[0]);uv=(R@(p-O))[:2]+[shift,0]
                if kind=='line':
                    q=line(uv,(R@axes)[:2])
                else:
                    # The circles lie in the planes. STEP 2D circles have positive sense.
                    if R[2]@axes[2]<0:continue
                    x=xy((R@axes[0])[:2],'DIRECTION')
                    center=xy(uv)
                    placement=emit(f"AXIS2_PLACEMENT_2D('',{center},{x})")
                    q=emit(f"CIRCLE('',{placement},{r:.16E})")
            else:
                if mode=='plane':continue
                if ent[s].startswith('SURFACE_OF_LINEAR_EXTRUSION'):
                    h,v=ref(s)
                    if not ent[h].startswith('CIRCLE'):continue
                else:
                    assert ent[s].startswith('CYLINDRICAL_SURFACE')
                    h=s
                O,R=pos(ref(h)[0])
                u,v,t=R@(ends[0]-O)
                a=math.atan2(v,u)%(2*math.pi)
                if kind=='arc':
                    if mode=='rail':continue
                    assert abs(axes[2]@R[2])>.9999999
                    q=line([a,t+shift],[np.sign(axes[2]@R[2]),0.])
                elif abs(axes@R[2])>.9999999:
                    if mode=='rim':continue
                    u1,v1,t1=R@(ends[1]-O)
                    du=math.atan2(u*v1-v*u1,u*u1+v*v1)
                    if mode=='constant':du=0.
                    q=line([a+shift,t],[du,t1-t])
                else:
                    # Tiny chord on a circular support. Deliberately separate from exact traces.
                    if mode!='chord':continue
                    u1,v1,t1=R@(ends[1]-O)
                    assert abs(t-t1)<1e-13
                    q=line([a,t+shift],[np.sign(u*v1-v*u1),0.])
            rep=emit(f"DEFINITIONAL_REPRESENTATION('',({q}),{ctx})")
            pcs.append(emit(f"PCURVE('',#{s},{rep})"))
        if pcs:
            q=emit(f"SURFACE_CURVE('',#{c},({','.join(pcs)}),.CURVE_3D.)")
            raw=raw.replace(f'#{e} = '+ent[e],f'#{e} = '+ent[e].replace(f'#{c},',q+','))
    return raw.replace('ENDSEC;\nEND-ISO',''.join(extra)+'ENDSEC;\nEND-ISO')
def test(x,w):
    a=shape(w)
    b=a.translate((-x['x'],0.,0.))
    z=check(x,b)
    return dict(**z,sha=hashlib.sha256(w.encode()).hexdigest(),faces=len(a.Faces()),edges=len(a.Edges()),world=a.isValid(),shells=len(a.Shells()),pc=w.count('= PCURVE('))
modes='base rim rail wall chord plane both constant'.split()
selected=['66','72','98','104','320','328','330','334','336']
if __name__=='__main__':
    for x,items in inputs():
        if 'few' in sys.argv and x['id'] not in selected:continue
        v=dict(id=x['id'])
        for m in modes:
            w=traces(items['world'],m)
            try:v[m]=test(x,w)
            except Exception as e:v[m]=dict(error=str(e))
            if x['id'] in selected and m in ['wall','both']:(d/(x['id']+'-'+m+'.step')).write_text(w)
        print(json.dumps(v),flush=True)
