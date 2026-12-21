"""Rebuild a rejected extension of the rule to oblique cap frames in a scratch tree."""
from pathlib import Path
import sys,subprocess,os
d=Path(__file__).parent
import hashlib
def projected(t):
    changes=[(491, 492, ['fn cap_reference(cyl: &CylinderSurface) -> Dir3 {\n']), (502, 505, ['    Dir3::new_normalize(dominant - axis * dominant.dot(axis))\n']), (517, 518, ['        let reference = cap_reference(cyl);\n']), (2568, 2571, ['        assert_eq!(*cap_reference(&c).as_ref(), Vec3::y());\n']), (2572, 2573, ['        let x = *cap_reference(&c).as_ref();\n', '        assert!(x.dot(*c.axis.as_ref()).abs() < 1e-14);\n', '        c.axis = Dir3::new_normalize(Vec3::new(-1., -1., -1.));\n', '        assert_eq!(*cap_reference(&c).as_ref(), x);\n'])]
    lines=t.splitlines(True)
    for i,j,replacement in reversed(changes):lines[i:j]=replacement
    raw=''.join(lines)
    assert hashlib.sha256(raw.encode()).hexdigest()=='265d83d4caca816dbb6c8d9568bfa86e27133f249548e0b1c75604cc29aed1d8'
    return raw
if __name__=='__main__':
    p=Path('crates/solidgrad-step/src/writer.rs')
    if len(sys.argv)>1:
        sys.stdout.write(projected(p.read_text()))
        sys.exit()
    sandbox=d/'candidate-source'
    sandbox.mkdir(exist_ok=False)
    bundle=subprocess.check_output(['git','archive','HEAD'])
    subprocess.run(['tar','-x','-C',str(sandbox)],input=bundle,check=True)
    (sandbox/p).write_text(projected((sandbox/p).read_text()))
    subprocess.run(['maturin','build','--locked','--release','--offline','--out',str((d/'experiment').resolve()),'-i',sys.executable],
                   cwd=sandbox,env=dict(os.environ,CARGO_TARGET_DIR=str(Path('target').resolve())),check=True)
    wheel,=(d/'experiment').glob('*.whl')
    subprocess.run(['uv','pip','install','--offline','--no-deps','--target',str(d/'experiment'),str(wheel)],check=True)
    with open(d/'projected.jsonl','w') as f:
        subprocess.run([sys.executable,str(d/'rotations.py')],env=dict(os.environ,PYTHONPATH=str(d/'experiment')+':.'),stdout=f,check=True)
