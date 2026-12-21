use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Program, ProgramSpec};
use solidgrad_geom::CylinderSurface;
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
        let p = Program::from_spec(r.spec).unwrap();
        let s = p.build_brep(&r.theta).unwrap();
        let t = &s.topology;
        let cylinder = |i: usize| {
            s.geometry.surfaces[i]
                .as_any()
                .downcast_ref::<CylinderSurface>()
        };
        let mut joins = vec![];
        for f in t.faces.values() {
            let i = f.surface_index;
            let Some(c) = cylinder(i) else { continue };
            let z = *c.axis.as_ref();
            for h in t.loop_half_edges(f.outer_loop) {
                let h = &t.half_edges[h];
                let peer = &t.half_edges[h.twin.unwrap()];
                let j = t.faces[t.loops[peer.loop_id.unwrap()].face.unwrap()].surface_index;
                if cylinder(j).is_none() {
                    continue;
                }
                let a = t.vertices[h.origin].point;
                let b = t.vertices[peer.origin].point;
                let ends = [a, b].map(|v| {
                    let arm = z.cross(v - c.center);
                    let old = (arm - c.y_dir() * c.radius).norm() / c.radius;
                    let pred = c.center + *c.ref_dir.as_ref() * c.radius + z * z.dot(v - c.center);
                    let error = (pred - v).norm() / c.radius;
                    json!({"xyz":[v.x,v.y,v.z],"old":old,"predicted":error})
                });
                joins.push(json!({"surface":i,"neighbor":j,"height":z.dot(b-a),"ends":ends,"steps":f.sketch_arc_steps}));
            }
        }
        println!("{}", json!({"id":r.id,"joins":joins}));
    }
}
