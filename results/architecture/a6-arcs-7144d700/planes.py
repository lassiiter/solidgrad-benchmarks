"""Separate plane translation effects from the motion of adjacent 3D geometry."""
from rounding import *
from placements import inspect_world
def kind(n):
    if abs(n[2])>.999999:return 'cap'
    if abs(n[0]*n[1])>1e-10:return 'oblique'
    return 'side'
def adjust(p,n):
    # Preserve the local plane equation when rounding X by keeping the point
    # on its in-plane line. Applied only to oblique sides, in this experiment.
    return -p*n[0]/n[1] if kind(n)=='oblique' else 0.
def native(a,b,s,dx):
    assert a['id']==b['id']
    shift=np.array([dx,0.,0.])
    out=[]
    for f,g in zip(a['planes'],b['planes'],strict=True):
        n=np.array(f['normal'])
        assert f['normal']==g['normal']
        p,q=map(np.array,[f['origin'],g['origin']])
        assert np.array_equal(p+shift,q)
        err=q-shift-p
        correction=adjust(err[0],n)
        corrected=q+[0.,correction,0.]
        def distances(e,h):
            assert np.array_equal(e['a']+shift,h['a']) and np.array_equal(e['b']+shift,h['b'])
            # Record signed distances for both endpoints and line midpoint.
            def values(w,origin):
                da=n@(w['a']-origin)/s;db=n@(w['b']-origin)/s
                return [da,db,(da+db)/2]
            return dict(local=values(e,p),world=values(h,q),corrected=values(h,corrected))
        groups=defaultdict(list)
        for e,h in zip(f['edges'],g['edges'],strict=True):
            groups['cylinder' if 'cyl' in e else 'line'].append(distances(e,h))
        out.append(dict(kind=kind(n),n=n.tolist(),origin=p.tolist(),shift=err[0]/s,normal=err@n/s,adjustment=correction/s,
            remainder=(corrected-shift-p)@n/s,edges=groups))
    return out
def inventory(w):
    ent,ref,pos,_,_=parse(w)
    return [(ref(ref(j)[0])[0],*pos(ref(j)[0])) for j,e in ent.items() if e.startswith('PLANE')]
def study(x,z,a,b):
    s=x['scale'];dx=x['x']
    record=dict(id=x['id'],native=native(a,b,s,dx))
    home=z['local'];world=z['world']
    groups=defaultdict(set)
    edits={};pose={};offset=[]
    for (i,p,R),(j,q,S) in zip(inventory(home),inventory(world),strict=True):
        n=R[2]
        assert max(abs(n-S[2]))<1e-12
        k=kind(n);groups[k].add(i)
        if k!='oblique':continue
        expected=p+[dx,0.,0.]
        assert np.array_equal(q,expected)
        e=q[0]-dx-p[0]
        new=q+[0.,adjust(e,n),0.]
        # With this chart change the projected displacement should vanish
        # up to local roundoff. Bound the change from the rounded world plane.
        delta=(new-q)@n
        assert abs(delta)<=8*np.finfo(float).eps*max(np.linalg.norm(q),s)
        placed=new-[dx,0.,0.]
        edits[i]=placed;pose[j]=new
        offset.append(dict(shift=delta/s,residual=(placed-p)@n/s))
    record['offset']=offset
    def edit(w,points):
        def point(m):
            if int(m[1]) not in points:return m[0]
            return f"#{m[1]} = CARTESIAN_POINT('', ("+', '.join(f'{u:.16E}' for u in points[int(m[1])])+'));'
        return re.sub(r"^#(\d+) = CARTESIAN_POINT\(.*;",point,w,flags=re.M)
    all_ids=set().union(*groups.values())
    v=altered(home,dx,all_ids)
    sides=groups['side']|groups['oblique']
    for k,lst in [('cap',groups['cap']),('sides',sides),('parallel',groups['side']),('oblique',groups['oblique'])]:
        record[k]=check(x,shape(altered(home,dx,lst)))
    record['local']=check(x,shape(home))
    record['all']=check(x,shape(v))
    record['recovered']=check(x,shape(edit(v,edits)))
    for k,text in [('world',world),('corrected',edit(world,pose))]:
        t=shape(text)
        record[k]=dict(direct=inspect_world(x,t),inverse=check(x,t.translate((-dx,0.,0.))))
    return record
if __name__=='__main__':
    v=rows('local-surfaces');w=rows('programs-surfaces')
    for x,z in inputs():
        i=int(x['id'])
        print(json.dumps(study(x,z,v[i],w[i]),allow_nan=False),flush=True)
