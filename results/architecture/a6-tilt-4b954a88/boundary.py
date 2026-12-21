"""Boundary probes for the existing axis-distance criterion, including axial translations."""
from explore import *
import hashlib
path=d/(sys.argv[1]+'-threshold.step')
for axis in (0.,1e8,1e9):
    for sign in (-1.,1.):
        for ratio in (.999999,1.,1.000001):
            for angle in (0.,31.,-31.,73.,-73.,90.):
                m=sg.Model()
                delta=(sign*ratio*3e6,0.,axis)
                c=m.cylinder(m.param('r',3.),8.).translate(*delta).rotate(angle,0.,0.)
                p=m.compile(c)
                item=dict(delta=delta,angle=angle,ratio=ratio)
                try:
                    p.export_step([3.],path)
                    raw=path.read_bytes()
                    shell=re.search(rb"CLOSED_SHELL\('', \(#(\d+), #(\d+), #(\d+)\)\)",raw)
                    item.update(hash=hashlib.sha256(raw).hexdigest(),same=p.capture([3.],circle_segments=32).export_step_bytes()==raw,
                        wall_first=int(shell[1])<int(shell[2])<int(shell[3]),seam=b'SEAM_CURVE' in raw,extrusion=b'EXTRUSION' in raw)
                    item.update(run(path,raw.decode(),angle,delta,'move'))
                except Exception as exc:item.update(error=str(exc))
                print(json.dumps(item),flush=True)
