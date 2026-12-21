use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{trace, Capture, Program, ProgramSpec};
use std::io::BufRead;
use std::sync::Arc;

#[derive(Deserialize)]
struct Input {
    id: String,
    spec: ProgramSpec,
    theta: [f64; 4],
}

fn main() {
    for line in std::io::stdin().lock().lines() {
        let row: Input = serde_json::from_str(&line.unwrap()).unwrap();
        let i = row.spec.output;
        let p = Arc::new(Program::from_spec(row.spec).unwrap());
        let build = match p.build_with_history(&row.theta) {
            Err(e) => {
                println!("{}", json!({"id":row.id,"failure":e.to_string()}));
                continue;
            }
            Ok(b) => b,
        };
        let h = match build.slot(i) {
            Ok(h) => h,
            Err(e) => {
                println!("{}",json!({"id":row.id,"no_history":format!("{e:?}")}));
                continue;
            }
        };
        let owner = |key| {
            let link=build.input(i,key).unwrap();
            build.solids()[link.operand].as_brep().unwrap().topology.faces[key.key()].surface_index
        };
        let discarded=h.discarded_walls().iter().copied().map(owner).collect::<Vec<_>>();
        let t = &build.solids()[i].as_brep().unwrap().topology;
        assert_eq!(t.faces.len(), h.faces().len());
        for (id, a) in &t.half_edges {
            let b = &t.half_edges[a.twin.unwrap()];
            assert_eq!(b.twin, Some(id));
            assert_eq!(b.origin, t.half_edge_dest(id));
        }
        let mut intervals = vec![];
        for trim in h.trims() {
            build.input(i, trim.face.source).unwrap();
            intervals.push(json!([
                format!("{:?}", trim.face.source.space()),
                format!("{:?}", trim.face.source.key()),
                format!("{:?}", trim.face.output.key()),
                trim.interval, owner(trim.face.source)
            ]));
        }
        let c = Capture::new(p.clone(), row.theta.to_vec(), 48, 2, None).unwrap();
        trace::take();
        c.plate_moments_jacobian().unwrap();
        c.plate_inertia_jacobian().unwrap();
        let rates = trace::take();
        c.plate_inertia_pullback([0.3, -0.7, 0.4, -0.2, 0.8, -0.5])
            .unwrap();
        let shared = trace::take();
        let at_event = h.at_support_change();
        assert_eq!(at_event, c.check_mesh_motion().is_err());
        assert_eq!(at_event, c.forward_velocities(3, 1e-6).is_err());
        assert_eq!(at_event, c.backward(&vec![[1., -0.2, 0.5]; c.positions().len()], 1e-6).is_err());
        if at_event {
            assert!(c.backward(&vec![[0.; 3]; c.positions().len()], 1e-6).is_err());
        }
        let mesh = trace::take();
        println!(
            "{}",
            json!({"event":at_event,"id":row.id,"faces":t.faces.len(),"intervals":intervals,"discarded":discarded,
            "rates":rates,"shared":shared,"mesh":mesh,"node":i})
        );
    }
}
