use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Program, ProgramSpec};
use std::io::BufRead;
#[derive(Deserialize)]
struct Input {
    id: String,
    spec: ProgramSpec,
    theta: Vec<f64>,
}
fn main() {
    for line in std::io::stdin().lock().lines() {
        let row: Input = serde_json::from_str(&line.unwrap()).unwrap();
        let i = row.spec.output;
        let p = Program::from_spec(row.spec).unwrap();
        let b = match p.build_with_history(&row.theta) {
            Err(e) => {
                println!("{}", json!({"id":row.id,"failure":e.to_string()}));
                continue;
            }
            Ok(b) => b,
        };
        let s = b.solids()[i].as_brep().unwrap();
        let t = &s.topology;
        let mut min = f64::INFINITY;
        for (id, e) in &t.half_edges {
            let peer = &t.half_edges[e.twin.unwrap()];
            assert_eq!(peer.twin, Some(id));
            assert_eq!(peer.origin, t.half_edge_dest(id));
            let d = (t.vertices[e.origin].point - t.vertices[peer.origin].point).norm();
            min = min.min(d);
        }
        let mut x = json!({"id":row.id,"faces":t.faces.len(),"min":min,"paired":true});
        match b.slot(i) {
            Ok(h) => {
                let owner = |f| {
                    let a = b.input(i, f).unwrap();
                    b.solids()[a.operand].as_brep().unwrap().topology.faces[f.key()].surface_index
                };
                let lost = h
                    .discarded_walls()
                    .iter()
                    .copied()
                    .map(owner)
                    .collect::<Vec<_>>();
                let mut spans = Vec::new();
                for trim in h.trims() {
                    let f = trim.face;
                    let face = &t.faces[f.output.key()];
                    let vs = t.loop_vertices(face.outer_loop);
                    let n = face.sketch_arc_steps.unwrap_or(1);
                    let length = (t.vertices[vs[0]].point - t.vertices[vs[n]].point).norm();
                    spans.push(json!([
                        format!("{:?}", f.source.space()),
                        owner(f.source),
                        trim.interval,
                        n,
                        length
                    ]));
                }
                x["intervals"] = json!(spans);
                x["discarded"] = json!(lost);
                x["event"] = json!(h.at_support_change());
            }
            Err(e) => x["no_history"] = json!(format!("{e:?}")),
        }
        println!("{}", x);
    }
}
