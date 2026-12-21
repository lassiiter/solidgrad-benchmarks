"""Diagnostic only. Change the reference direction of the short cylinder, keeping all edge data fixed."""
import math,re,json,tempfile
from pathlib import Path
import cadquery as cq
from OCP.BRep import BRep_Tool
from OCP.BRepTools import BRepTools
from OCP.BRepCheck import BRepCheck_Analyzer
d=Path(__file__).parent
with tempfile.TemporaryDirectory() as tmp:
    q=Path(tmp)/'test.step'
    for p in sorted(d.glob('[0-9]*.step')):
        raw=p.read_text()
        # Only the right cylinder is centered beyond the wall.
        entities={int(k):v for k,v in re.findall('^#([0-9]+) = (.+);',raw,re.M)}
        def refs(val):return list(map(int,re.findall('#([0-9]+)',val)))
        def vec(val):return list(map(float,val.split('(')[-1].split(')')[0].split(',')))
        for v in entities.values():
            if v.startswith('CYLINDRICAL_SURFACE'):
                loc,z,u=refs(entities[refs(v)[0]])
                if vec(entities[loc])[0]>120000:break
        else:continue
        x,y,_=vec(entities[u])
        def check():
            a=cq.importers.importStep(str(q)).val()
            f=min((f for f in a.Faces() if f.geomType()=='CYLINDER'),key=lambda f:f.Area())
            lo,hi,*_=BRepTools.UVBounds_s(f.wrapped)
            return dict(valid=a.isValid(),solids=len(a.Solids()),area=f.Area(),u=lo,sweep=hi-lo,tol=max(BRep_Tool.Tolerance_s(e.wrapped) for e in f.Edges()))
        for angle in [0.,math.pi/2,math.pi,math.pi-5.17638e-10,math.pi+5.17638e-10]:
            c,s=math.cos(angle),math.sin(angle)
            a,b=x*c-y*s,x*s+y*c
            q.write_text(raw.replace(f'#{u} = '+entities[u],f"#{u} = DIRECTION('', ({a:.15E}, {b:.15E}, 0.0E0))"))
            try:r=check()
            except Exception as e:r=dict(error=repr(e))
            print(json.dumps(dict(id=p.stem,angle=angle,**r)),flush=True)
