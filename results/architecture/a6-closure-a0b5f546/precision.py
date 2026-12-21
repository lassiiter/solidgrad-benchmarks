from pathlib import Path
import cadquery as cq,tempfile,json
d=Path(__file__).parent
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'test.step'
    for f in sorted(d.glob('[0-9]*.step')):
        for tol in ['1.0E-6','1.0E-7','1.0E-8','1.0E-9','1.0E-10']:
            p.write_text(f.read_text().replace('LENGTH_MEASURE(1.0E-6)','LENGTH_MEASURE('+tol+')'))
            a=cq.importers.importStep(str(p)).val()
            print(json.dumps(dict(id=f.stem,tol=tol,valid=a.isValid(),solids=len(a.Solids()),faces=len(a.Faces()))))
