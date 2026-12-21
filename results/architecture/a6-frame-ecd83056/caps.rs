use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Program, ProgramSpec};
use solidgrad_geom::{CylinderSurface, Plane};
use solidgrad_math::Point3;
use std::io::BufRead;

#[derive(Deserialize)]
struct Row {
    id: String,
    spec: ProgramSpec,
    theta: Vec<f64>,
}
fn main() {
    for line in std::io::stdin().lock().lines() {
        let r: Row = serde_json::from_str(&line.unwrap()).unwrap();
        let mut out = json!({"id":r.id});
        let p = Program::from_spec(r.spec).unwrap();
        match p.build_brep(&r.theta) {
            Err(e) => out["failure"] = json!(e.to_string()),
            Ok(s) => {
                let t = &s.topology;
                let xyz = |v: Point3| [v.x, v.y, v.z];
                let mut caps = Vec::new();
                let mut rails = Vec::new();
                for f in t.faces.values() {
                    let surf = s.geometry.surfaces[f.surface_index].as_any();
                    if let Some(plane) = surf.downcast_ref::<Plane>() {
                        if plane.normal_dir.as_ref().z.abs() < 0.999999999 {
                            continue;
                        }
                        assert!(f.inner_loops.is_empty());
                        let mut rim = Vec::new();
                        for h in t.loop_half_edges(f.outer_loop) {
                            let face = t.loops
                                [t.half_edges[t.half_edges[h].twin.unwrap()].loop_id.unwrap()]
                            .face
                            .unwrap();
                            let other = s.geometry.surfaces[t.faces[face].surface_index].as_any();
                            let a = xyz(t.vertices[t.half_edges[h].origin].point);
                            let b = xyz(t.vertices[t.half_edge_dest(h)].point);
                            let arc = other
                                .downcast_ref::<CylinderSurface>()
                                .map(|c| json!([c.center.x, c.center.y, c.radius]));
                            rim.push(json!({"a":a,"b":b,"arc":arc}));
                        }
                        caps.push(json!({"z":plane.origin.z,"rim":rim}));
                    }
                }
                for edge in t.edges.values() {
                    let h = edge.half_edge;
                    let a = t.vertices[t.half_edges[h].origin].point;
                    let b = t.vertices[t.half_edge_dest(h)].point;
                    if a.z != b.z {
                        rails.push(json!([xyz(a), xyz(b)]));
                    }
                }
                out["caps"] = json!(caps);
                out["rails"] = json!(rails);
                out["vertices"] = json!(t
                    .vertices
                    .values()
                    .map(|v| xyz(v.point))
                    .collect::<Vec<_>>());
            }
        }
        println!("{}", out);
    }
}
