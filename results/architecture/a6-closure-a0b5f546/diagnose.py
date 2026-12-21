from pathlib import Path
from solidgrad import _solidgrad as sg
from OCP.BRepCheck import BRepCheck_Analyzer
import cadquery as cq,json
d=Path(__file__).parent
for r in map(json.loads,open(d/'programs.jsonl')):
    if int(r['id']) not in [26,27,28,189,190,221,222,229,230,237,238,245,246]:continue
    p=sg.Program.from_json(json.dumps(r['spec']))
    path=d/(r['id']+'.step')
    path.write_bytes(p.export_step_bytes(r['theta']))
    s=cq.importers.importStep(str(path)).val()
    a=BRepCheck_Analyzer(s.wrapped)
    def messages(b):
        stat=a.Result(b.wrapped)
        seen=set(stat.Status())
        stat.InitContextIterator()
        while stat.MoreShapeInContext():
            seen.update(stat.StatusOnShape())
            stat.NextShapeInContext()
        return [str(k).split('.')[-1] for k in seen if 'NoError' not in str(k)]
    print(r['id'],a.IsValid(),[(b.ShapeType(),i,messages(b)) for shapes in [s.Solids(),s.Shells(),s.Faces(),s.Wires(),s.Edges(),s.Vertices()] for i,b in enumerate(shapes) if messages(b)][:7],flush=True)
