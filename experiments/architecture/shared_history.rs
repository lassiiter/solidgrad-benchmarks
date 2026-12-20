//! Run as a temporary solidgrad-core example from the kernel root.
//! The first cutter instance spins, the second reuses the unrotated cylinder.
use solidgrad::solidgrad_booleans::history::StationKind;
use solidgrad_core::{Expr, NodeOp, Program, ProgramSpec};
use solidgrad_math::Point3;
use std::collections::HashSet;
use std::fs;

fn probe(spec: &ProgramSpec, r: f64, x: f64, segments: u32, arc: f64) {
    let mut graph = spec.clone();
    let c = Expr::constant;
    let angle = arc / r;
    let NodeOp::Cylinder { segments: n, .. } = &mut graph.nodes[0] else {
        unreachable!()
    };
    *n = segments;
    graph.nodes.insert(
        1,
        NodeOp::Rotate {
            target: 0,
            x_deg: c(0.),
            y_deg: c(0.),
            z_deg: c(angle.to_degrees()),
        },
    );
    let NodeOp::Translate { target, .. } = &mut graph.nodes[2] else {
        unreachable!()
    };
    *target = 1;
    graph.nodes[5] = NodeOp::Difference { a: 4, b: 2 };
    graph.nodes[6] = NodeOp::Difference { a: 5, b: 3 };
    graph.output = 6;
    let program = Program::from_spec(graph).unwrap();
    print!("{r},{x},{segments},{arc},");
    let theta = [r, x];
    let (a, b) = match (
        program.build_all_solids(&theta),
        program.build_with_history(&theta),
    ) {
        (Ok(a), Ok(b)) => (a, b),
        (Err(e), Err(f)) => {
            println!("{},build_error,,,,", e.to_string() == f.to_string());
            eprintln!("construction refusal {r} {x} {segments} {arc} {e}");
            return;
        }
        _ => panic!("construction status changed"),
    };
    let same = [5, 6].iter().all(|&at| {
        let (u, v) = (&a[at], &b.solids()[at]);
        let (m, n) = (u.to_mesh(segments), v.to_mesh(segments));
        u.names().unwrap().faces == v.names().unwrap().faces
            && u.fidelity() == v.fidelity()
            && m.vertices == n.vertices
            && m.indices == n.indices
            && m.normals == n.normals
            && m.face_ids == n.face_ids
    });
    let rims = match b.rims(6) {
        Ok(rims) => rims,
        Err(e) => {
            println!("{same},{e:?},,,,");
            return;
        }
    };
    let t = &b.solids()[6].as_brep().unwrap().topology;
    let mut good = rims.len() == 4;
    let mut vertices = HashSet::new();
    let mut combined = 0;
    let mut seams = 0;
    let mut worst = 0_f64;
    for (i, rim) in rims.iter().enumerate() {
        let (node, instance, cx, spin) = if i < 2 {
            (5, 2, x, angle)
        } else {
            (6, 3, 20. - x, 0.)
        };
        let z = (i % 2) as f64 * 6.;
        let center = Point3::new(cx, 5., z);
        let seam = Point3::new(cx + r * spin.cos(), 5. + r * spin.sin(), z);
        let op = b.cut(node).unwrap();
        good &= rim.created_at == node
            && op
                .origin(rim.original.wall)
                .and_then(|f| b.input(node, f.source).ok())
                .is_some_and(|link| link.base == 0 && link.operand == instance);
        worst = worst
            .max((rim.original.circle.center - center).norm())
            .max((rim.original.circle.radius - r).abs())
            .max((rim.original.axial - z - 1.).abs());
        let src = &b.solids()[node].as_brep().unwrap().topology;
        good &= rim.original.stations().len() == rim.stations.len();
        let before = seams;
        for (old, new) in rim.original.stations().iter().zip(&rim.stations) {
            let p = t.vertices[new.vertex].point;
            good &= vertices.insert(new.vertex)
                && old.kind == new.kind
                && src.vertices[old.vertex].point == p;
            worst = worst
                .max(((p.x - cx).hypot(p.y - 5.) - r).abs())
                .max((p.z - z).abs());
            if new.kind != StationKind::Grid {
                seams += 1;
                combined += usize::from(new.kind == StationKind::GridAndSeam);
                worst = worst.max((p - seam).norm());
            }
        }
        good &= seams == before + 1;
    }
    let status = if good && worst <= 1e-8 {
        "verified"
    } else {
        "mismatch"
    };
    println!(
        "{same},{status},{},{seams},{combined},{worst:e}",
        vertices.len()
    );
}

fn main() {
    let fixture =
        fs::read_to_string("crates/solidgrad-core/tests/fixtures/shared_tool.json").unwrap();
    let spec: ProgramSpec = serde_json::from_str(&fixture).unwrap();
    let mut seed = 175903_u64;
    let mut unit = || {
        seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
        (seed >> 11) as f64 / 9007199254740992.
    };
    println!("radius,x,segments,arc,parity,status,points,seams,combined,worst_mm");
    for i in 0..16 {
        let r = 0.5 + 1.5 * unit();
        let x = 2.5 + 5. * unit();
        let n = [24, 32, 64, 128][i % 4];
        for arc in [0., -2e-5, 2e-5, r * (unit() - 0.5), 5e-7] {
            probe(&spec, r, x, n, arc);
        }
    }
}
