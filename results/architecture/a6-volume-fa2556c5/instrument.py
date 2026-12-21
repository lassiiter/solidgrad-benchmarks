from pathlib import Path
d=Path(__file__).parent
b=Path('crates/solidgrad-booleans/src')
p=b/'api.rs'
s=p.read_text()
a='    let inverted = validate_boolean_result(&result_mesh).is_err();'
s=s.replace(a,a+"""
    let dump = |name:&str,m:&TriangleMesh|{
        eprintln!("mesh {} {} {:?} {:?}", name, crate::validate::mesh_signed_volume(m),m.vertices.iter().map(|&v| v as f64).collect::<Vec<_>>(),m.indices);
    };
    let brep=result.as_brep().unwrap();
    eprintln!("general {} {} {} {} {}",crate::validate::paired_boundary(brep),brep.topology.faces.len(),inverted,flagged,sphere_unrepresentable);
    dump("result",&result_mesh);""")
a='            (a, b)\n        });'
assert s.count(a)==1
s=s.replace(a,'            dump("stock",&a); dump("tool",&b);\n'+a)
p.write_text(s)
p=b/'arc_opening/tangent.rs'
s=p.read_text().replace('return None;', 'eprintln!("decline {}", line!()); return None;')
s=s.replace('let trim = notch::clip', 'eprintln!("notch"); let trim = notch::clip').replace('let solid = section.assemble(', 'eprintln!("assemble"); let solid = section.assemble(')
s=s.replace('    if !runs.is_empty()', '    eprintln!("turn {} {}", (turns-TAU).abs(),normals.iter().zip(normals.iter().cycle().skip(1)).map(|(a,b)|(a.1-b.0).norm()).fold(0.,f64::max));\n    if !runs.is_empty()')
p.write_text(s)
s=(d/'inspect.rs').read_text().replace('let mut out =','eprintln!("row {}",r.id); let mut out =').replace('out["raw"] =','eprintln!("raw"); out["raw"] =')
(d/'probe.rs').write_text(s)
