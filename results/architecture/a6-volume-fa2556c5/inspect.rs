use serde::Deserialize;
use serde_json::json;
use solidgrad::solidgrad_booleans::{boolean_op_reported_exact, BooleanOp};
use solidgrad_core::{NodeOp, Program, ProgramSpec};
use std::io::BufRead;
#[derive(Deserialize)]
struct Row {
    id: String,
    spec: ProgramSpec,
    theta: Vec<f64>,
}
fn main() {
    for line in std::io::stdin().lock().lines() {
        let mut r: Row = serde_json::from_str(&line.unwrap()).unwrap();
        let mut out = json!({"id":r.id});
        let i = r
            .spec
            .nodes
            .iter()
            .position(|n| matches!(n, NodeOp::Difference { .. }))
            .unwrap();
        let NodeOp::Difference { a, b } = r.spec.nodes[i] else {
            unreachable!()
        };
        let p = Program::from_spec(r.spec.clone()).unwrap();
        match p.build_with_history(&r.theta) {
            Err(e) => out["failure"] = json!(e.to_string()),
            Ok(build) => {
                let Some(s) = build.solids()[r.spec.output].as_brep() else {
                    panic!()
                };
                let t = &s.topology;
                let mut missing = 0;
                let mut invalid = 0;
                let mut min = f64::INFINITY;
                for (k, h) in &t.half_edges {
                    let Some(peer) = h.twin.and_then(|k| t.half_edges.get(k)) else {
                        missing += 1;
                        continue;
                    };
                    let length =
                        (t.vertices[peer.origin].point - t.vertices[h.origin].point).norm();
                    min = min.min(length);
                    if peer.twin != Some(k)
                        || peer.edge != h.edge
                        || h.edge.is_none()
                        || t.half_edge_dest_opt(k) != Some(peer.origin)
                    {
                        invalid += 1
                    }
                }
                out["body"] = json!({"faces":t.faces.len(),"shells":t.shells.len(),"solids":t.solids.len(),"edges":t.edges.len(),"directed":t.half_edges.len(),"missing":missing,"invalid":invalid,"min":min,"paired":missing==0&&invalid==0&&2*t.edges.len()==t.half_edges.len(),"split":t.split_arc_opening,"history":format!("{:?}",build.slot(i).map(|x|x.at_support_change()))});
            }
        }
        r.spec.nodes.truncate(i);
        let input = |output| {
            let mut spec = r.spec.clone();
            spec.output = output;
            Program::from_spec(spec)
                .unwrap()
                .build_solid(&r.theta)
                .unwrap()
        };
        let (sa, sb) = (input(a), input(b));
        let (stock, tool) = (sa.as_brep().unwrap(), sb.as_brep().unwrap());
        let wall = stock
            .topology
            .vertices
            .values()
            .map(|v| v.point.x)
            .fold(f64::NEG_INFINITY, f64::max);
        let gap = tool
            .topology
            .vertices
            .values()
            .map(|v| wall - v.point.x)
            .min_by(|a, b| a.abs().total_cmp(&b.abs()))
            .unwrap();
        out["input_gap"] = json!(gap);
        out["raw"] = match boolean_op_reported_exact(stock, tool, BooleanOp::Difference, 32) {
            Ok((_, z)) => {
                json!({"fidelity":format!("{:?}",z.fidelity),"open":z.open_edges,"overused":z.overused_edges,"reason":format!("{:?}",z.reason)})
            }
            Err(e) => json!({"failure":e.to_string()}),
        };
        println!("{}", out);
    }
}
