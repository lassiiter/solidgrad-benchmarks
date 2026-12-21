"""Inspect the narrow cylinder after OCCT exchange, including its parametric wire."""
import json,cadquery as cq
from pathlib import Path
from OCP.BRepTools import BRepTools
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRep import BRep_Tool
from OCP.Precision import Precision
for p in sorted(Path(__file__).parent.glob('[0-9]*.step')):
    s=cq.importers.importStep(str(p)).val()
    a=BRepCheck_Analyzer(s.wrapped)
    face=min((f for f in s.Faces() if f.geomType()=='CYLINDER'),key=lambda f:f.Area())
    u0,u1,v0,v1=BRepTools.UVBounds_s(face.wrapped)
    wire=face.outerWire()
    print(json.dumps(dict(id=p.stem,valid=s.isValid(),face_valid=a.IsValid(face.wrapped),wire_valid=a.IsValid(wire.wrapped),umin=u0,umax=u1,sweep=u1-u0,pconfusion=Precision.PConfusion_s(),area=face.Area(),tolerance=BRep_Tool.Tolerance_s(face.wrapped),edges=[(e.geomType(),e.Length(),BRep_Tool.Tolerance_s(e.wrapped)) for e in wire.Edges()])))
