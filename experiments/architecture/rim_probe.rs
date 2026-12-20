//! Sweep near-coincident cutter seams and tool ends without filtering failures.
//! Run as a temporary solidgrad-booleans example. See the result manifest.
use solidgrad_booleans::{
    boolean_op_reported_exact,
    history::{difference_exact, StationKind},
    BooleanOp,
};
use solidgrad_math::{Point3, Transform};
use solidgrad_primitives::{make_cube, make_cylinder};

fn probe(radius: f64, segments: u32, arc: f64, overhang: f64) {
    let plate = make_cube(16., 16., 6.);
    let angle = arc / radius;
    let pose = Transform::translation(8., 8., -overhang).then(&Transform::rotation_z(angle));
    let mut tool = make_cylinder(radius, 8., segments);
    for v in tool.topology.vertices.values_mut() {
        v.point = pose.apply_point(&v.point);
    }
    for surface in &mut tool.geometry.surfaces {
        *surface = surface.transform(&pose);
    }
    let plain = boolean_op_reported_exact(&plate, &tool, BooleanOp::Difference, segments);
    let recorded = difference_exact(&plate, &tool, segments);
    print!("{radius},{segments},{arc},{overhang},");
    let (cut, parity) = match (plain, recorded) {
        (Ok((body, report)), Ok(cut)) => {
            let a = body.to_mesh(segments);
            let b = cut.result.to_mesh(segments);
            let same = report.fidelity == cut.report.fidelity
                && report.reason == cut.report.reason
                && report.open_edges == cut.report.open_edges
                && report.overused_edges == cut.report.overused_edges
                && report.missed_cut == cut.report.missed_cut
                && a.vertices == b.vertices
                && a.indices == b.indices
                && a.normals == b.normals
                && a.face_ids == b.face_ids;
            (cut, same)
        }
        (Err(a), Err(b)) => {
            println!("error,error,{},no_solid,,,,", a == b);
            eprintln!("refusal {radius} {segments} {arc} {overhang} {a:?}");
            return;
        }
        _ => panic!("recording changed construction success"),
    };
    let reason = cut.report.reason.map(|r| r.as_str()).unwrap_or("none");
    print!("{:?},{reason},{parity},", cut.report.fidelity);
    let history = match cut.history {
        Ok(h) => h,
        Err(e) => {
            println!("{e:?},,,,");
            return;
        }
    };
    let t = &cut.result.as_brep().unwrap().topology;
    let mut count = 0;
    let mut seams = 0;
    let mut coincident = 0;
    let mut worst = 0.0_f64;
    for (rim, z) in history.rims().iter().zip([0., 6.]) {
        let center = Point3::new(8., 8., z);
        let expected = Point3::new(8. + radius * angle.cos(), 8. + radius * angle.sin(), z);
        worst = worst
            .max((center - rim.circle.center).norm())
            .max((rim.axial - z - overhang).abs())
            .max((rim.circle.radius - radius).abs());
        for s in rim.stations() {
            let p = t.vertices[s.vertex].point;
            let radial = (p.x - 8.).hypot(p.y - 8.);
            worst = worst.max((p.z - z).abs()).max((radial - radius).abs());
            count += 1;
            if s.kind != StationKind::Grid {
                seams += 1;
                worst = worst.max((p - expected).norm());
                coincident += usize::from(s.kind == StationKind::GridAndSeam);
            }
        }
    }
    println!("verified,{count},{seams},{coincident},{worst:e}");
}

fn main() {
    println!("radius,segments,arc,overhang,fidelity,reason,parity,history,points,seams,coincident,max_mm");
    for r in [0.5, 2., 5.] {
        for n in [24, 192] {
            probe(r, n, 0., 1.);
            for offset in [
                1e-8, 2e-7, 9e-7, 1.1e-6, 2e-5, 1e-4, 5e-4, 0.0014, 0.0016, 0.005, 0.01,
            ] {
                for sign in [-1., 1.] {
                    probe(r, n, sign * offset, 1.);
                }
            }
            for end in [0., 1e-7, 7e-7, 1.1e-6, 1e-5, 0.02] {
                probe(r, n, 0., end);
            }
        }
    }
}
