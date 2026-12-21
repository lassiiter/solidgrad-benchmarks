"""Inspect the actual triangle boundary and compare samples to the authored surfaces."""
from shift import *
from collections import Counter
def mesh(part,kind,extra):
    h=capture(part,True)
    pts=coords(h.vertices_f64_bytes())
    tri=np.frombuffer(h.triangles_u32_bytes(),np.uint32).reshape(-1,3)
    faces=np.frombuffer(h.triangle_faces_u32_bytes(),np.uint32)
    links={}
    for fi,(a,b,c) in zip(faces,tri,strict=True):
        for u,v in [(a,b),(b,c),(c,a)]:
            k=tuple(sorted((int(u),int(v))))
            links.setdefault(k,[]).append([int(u),int(v),int(fi)])
    bad={k:v for k,v in links.items() if len(v)!=2 or v[0][:2]!=v[1][1::-1]}
    r,l,a,shift,sx,sy,hgt,ox,oy,oz,tx,ty,common,final,pose=part['theta']
    x,y,z=(pts-extra).T
    c,s=math.cos(math.radians(pose)),math.sin(math.radians(pose))
    x,y,z=x-1.25*common,c*y+s*z,c*z-s*y
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    dx,dy=x-(10+shift+tx),y-(7.5+ty)
    u,v=c*dx+s*dy,c*dy-s*dx
    arc=np.hypot(np.maximum(abs(u)-l/2,0.),v)-r
    if kind=='cut':
        surface=np.maximum.reduce([ox-x,x-ox-sx,oy-y,y-oy-sy,oz-z,z-oz-hgt,-arc])
    else:surface=np.maximum.reduce([arc,-1-z,z-11])
    return dict(vertices=len(pts),triangles=len(tri),bad=len(bad),euler=len(pts)-len(links)+len(tri),
        count=dict(Counter(len(v) for v in bad.values())),max_residual=float(abs(surface).max()),
        offending=[dict(edge=k,uses=v,length=float(np.linalg.norm(pts[k[0]]-pts[k[1]]))) for k,v in bad.items()])
for tags,a,b in poses():
    t=b['theta']
    off=np.array(tags['offset'])+[t[2],t[13],t[0]]
    print(json.dumps(dict(**tags,local=mesh(a,tags['form'],0),placed=mesh(b,tags['form'],off))),flush=True)
