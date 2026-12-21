"""Compare support-preserving variants on the unmodified reference inputs."""
from frames import *
from diagnose import points,refs as ids
def variant(raw,cap=False,wall=False,align=False):
    entries={int(k):v for k,v in re.findall(r'^#(\d+) = (.*);',raw,re.M)}
    circles={}
    for i,e in entries.items():
        if e.startswith(('CIRCLE','CYLINDRICAL_SURFACE')):
            ax=ids(e)[0];a,b,c=ids(entries[ax])
            circles[i]=(points(entries[a]),float(e.rsplit(',',1)[1][:-1]),ax,a,b,c)
    walls=set()
    ends={}
    for i,e in entries.items():
        if e.startswith('SURFACE_OF_LINEAR_EXTRUSION'):
            j=ids(e)[0];walls.add(j)
            if wall:
                _,r,ax,*_=circles[j]
                entries[i]=f"CYLINDRICAL_SURFACE('', #{ax}, {r:.15E})"
        if e.startswith("CYLINDRICAL_SURFACE"):walls.add(i)
        if e.startswith('EDGE_CURVE'):
            p,q,j=ids(e);ends[j]=points(entries[ids(entries[p])[0]])
    def triple(v):return ', '.join(f'{x:.16E}' for x in v)
    if cap:
        for i in circles.keys()-walls:
            p,r,ax,a,b,c=circles[i]
            (u,v,_),R,*_=min((circles[j] for j in walls),key=lambda k:math.dist(p[:2],k[0][:2]))
            ctr=(u,v,p[2])
            entries[a]=f"CARTESIAN_POINT('', ({triple(ctr)}))"
            entries[i]=f"CIRCLE('', #{ax}, {R:.15E})"
            if align:
                radial=np.array(ends[i])-ctr
                entries[c]=f"DIRECTION('', ({triple(radial/np.linalg.norm(radial))}))"
    return re.sub(r'^#(\d+) = (.*);',lambda m:'#'+m[1]+' = '+entries[int(m[1])]+';',raw,flags=re.M)
if __name__=='__main__':
    for x,b in zip(programs,rows('before'),strict=True):
        if b.get('direct',{}).get('properties',0)<=1e-8:continue
        raw=export(x)
        rec=dict(id=x['id'])
        for key,params in [('wall',(0,1,0)),('support',(1,0,0)),('align',(1,0,1)),('both',(1,1,1))]:
            try:
                a=shape(variant(raw,*params))
                rec[key]=check(x,a.translate((-x['x'],0.,0.)))
            except Exception as e:rec[key]={'error':str(e)}
        print(json.dumps(rec),flush=True)
