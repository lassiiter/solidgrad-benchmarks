"""Solve the paired-chord area equation at high precision for the short strip."""
import json,sys
from pathlib import Path
import mpmath as mp
import numpy as np
from solidgrad import _solidgrad as sg
mp.mp.dps=64
d=Path(__file__).parent

def verify(row):
    t=list(map(mp.mpf,row['edit']))
    def rail(r,length,degrees,shift):
        angle=mp.radians(degrees)
        cx=10+shift+length/2*mp.cos(angle)
        cy=mp.mpf('7.5')+length/2*mp.sin(angle)
        beta=mp.acos((20-cx)/r)
        # The short strip runs clockwise from the split to the upper exit.
        h=(angle-beta)/16
        return r,angle,cx,cy,h
    h=rail(*t)[4]
    k=int(mp.ceil(mp.log((2*h)/(mp.pi/32),mp.mpf('1.25'))-mp.mpf('1e-9')))
    upper=mp.pi/32*mp.mpf('1.25')**k
    def coord(r,length,degrees,shift):
        r,angle,cx,cy,h=rail(r,length,degrees,shift)
        # Equal area error per chord pair, solved without a series.
        loss=mp.mpf('1.125')*(upper/2)**3/6
        offset=mp.acos((h-loss)/mp.sin(h))
        phi=angle-h-offset
        return cx+r*mp.cos(phi),cy+r*mp.sin(phi)
    ref=list(map(float,coord(*t)))
    rates=np.array([[float(mp.diff(lambda q:coord(*(t[:k]+[q]+t[k+1:]))[a],t[k])) for a in range(2)] for k in range(4)])
    p=sg.Program.from_json(json.dumps(row['spec']))
    h=p.capture(row['edit'],row['n'])
    v=np.frombuffer(h.vertices_f64_bytes(),'d').reshape(-1,3)
    ids=np.flatnonzero((abs(v[:,:2]-ref).max(axis=1)<1e-9)&(abs(v[:,2])<1e-9))
    assert len(ids)==1, (len(ids),ref,min(abs(v[:,:2]-ref).max(axis=1)))
    i=int(ids[0])
    j=np.array([np.frombuffer(h.forward_velocities_bytes(n),'d').reshape(-1,3)[i,:2] for n in range(4)])
    err=abs(j-rates)/np.maximum(1.,abs(rates))
    y=lambda r:coord(r,*t[1:])[1]
    targets=[]
    for delta in ['2e-7','1e-7','5e-8','2.5e-8','1.25e-8','6.25e-9']:
        step=mp.mpf(delta)
        targets.append(float((y(t[0]+step)-y(t[0]-step))/(2*step)))
    return dict(node=i,bin=k,reference=ref,position=float(abs(v[i,:2]-ref).max()),rates=rates.tolist(),native=j.tolist(),
                max_scaled=float(err.max()),radius_stencil=targets)
for row in map(json.loads,open(d/'edits.jsonl')):
    if row['split'] and row['gap']>=1e-5:
        try:out=verify(row)
        except Exception as e:out=dict(failure=repr(e))
        print(json.dumps({k:row[k] for k in ('id','n','gap')}|out,allow_nan=False))
