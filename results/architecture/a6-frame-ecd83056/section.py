"""Integrate the native cap loops against the original local section quadrature."""
from pathlib import Path
import json,math,numpy as np
from collections import defaultdict
d=Path(__file__).parent
def rows(name):return list(map(json.loads,open(d/(name+'.jsonl'))))
def moments(r,x,n):
    # Positive winding per cap piece. Shared interior edges cancel.
    s=x['scale'];dx=x['x']
    q,w=np.polynomial.legendre.leggauss(n)
    q=(q+1)/2;w=w/2
    def xy(p):return (p[0]-dx)/s,p[1]/s
    def integral(X,Y,dY):
        # Green's theorem, primitives with respect to x.
        return np.array([w@(g*dY) for g in (X,X**2/2,X*Y,X**3/3,X**2*Y/2,X*Y**2)])
    def line(a,b):
        x,y=a;u,v=b
        return integral(x+(u-x)*q,y+(v-y)*q,v-y)
    caps=defaultdict(list)
    gaps=[];zerr=[]
    for c in r['caps']:
        total=np.zeros(6)
        for e in c['rim']:
            a,b=map(xy,(e['a'],e['b']))
            zerr.append(abs(e['a'][2]-c['z'])/s)
            if not e['arc']:
                total+=line(a,b)
                continue
            u,v=xy(e['arc'])
            radius=e['arc'][2]/s
            def angle(p):return math.atan2(p[1]-v,p[0]-u)
            t=angle(a);dt=math.remainder(angle(b)-t,2*math.pi)
            assert abs(dt)<1.
            def project(t):return u+radius*math.cos(t),v+radius*math.sin(t)
            A,B=project(t),project(t+dt)
            gaps.extend([math.dist(a,A),math.dist(b,B)])
            # Explicit radial corrections connect off-support stations.
            co=np.cos(t+dt*q);si=np.sin(t+dt*q)
            total+=line(a,A)+integral(u+radius*co,v+radius*si,radius*co*dt)+line(B,b)
        caps[round(c['z']/s)].append(total*np.sign(total[0]))
    assert sorted(caps)==[0,10]
    def extrude(k):
        A,x,y,xx,xy_,yy=sum(caps[k])
        xx-=x*x/A;xy_-=x*y/A;yy-=y*y/A;zz=A*100/12
        return np.array([10*A,10*x,10*y,50*A,10*(yy+zz),10*(xx+zz),10*(xx+yy),-10*xy_,0.,0.])
    return extrude(0),extrude(10),max(gaps,default=0),max(zerr),max((math.dist(xy(a),xy(b)) for a,b in r['rails'] if abs(a[2]-b[2])>5*s),default=0.)
def diff(a,b):return float(max(abs(a-b)/np.maximum(1.,abs(b))))
refs={tuple(x['theta']):np.array(x['values']) for x in rows('control')}
for x,r in zip(rows('programs'),rows('caps'),strict=True):
    assert x['id']==r['id']
    if 'failure' in r:continue
    a,b,g,z,t= moments(r,x,32)
    u,v,*_=moments(r,x,16)
    ref=refs[tuple(x['theta'])]
    print(json.dumps(dict(id=r['id'],low=a.tolist(),high=b.tolist(),gap=g,plane=z,rail=t,quad=max(diff(a,u),diff(b,v)),error=max(diff(a,ref),diff(b,ref)),sym=diff(a,b))))
