use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Program, ProgramSpec};
use solidgrad_geom::{CylinderSurface, Plane};
use std::io::BufRead;

#[derive(Deserialize)]
struct Row {
    id: String,
    spec: ProgramSpec,
    theta: Vec<f64>,
}
use solidgrad_topo::Orientation;
fn main() {
    for line in std::io::stdin().lock().lines() {
        let r: Row = serde_json::from_str(&line.unwrap()).unwrap();
        let s = Program::from_spec(r.spec)
            .unwrap()
            .build_brep(&r.theta)
            .unwrap();
        let t = &s.topology;
        let faces = &t.shells[t.solids[s.solid_id].outer_shell].faces;
        assert_eq!(faces.len(), 3);
        let mut sides = vec![];
        let mut directions = vec![];
        let mut edges = vec![];
        for &id in faces {
            let face = &t.faces[id];
            assert_eq!(face.orientation, Orientation::Forward);
            assert!(face.inner_loops.is_empty());
            let mut paired = vec![];
            for h in t.loop_half_edges(face.outer_loop) {
                let twin = t.half_edges[h].twin.unwrap();
                assert_eq!(t.half_edges[twin].twin, Some(h));
                assert_eq!(t.half_edges[h].origin, t.half_edge_dest(twin));
                let near = t.loops[t.half_edges[twin].loop_id.unwrap()].face.unwrap();
                paired.push(faces.iter().position(|&x| x == near).unwrap());
            }
            edges.push(paired);
            let surf = s.geometry.surfaces[face.surface_index].as_any();
            let axis = if let Some(c) = surf.downcast_ref::<CylinderSurface>() {
                sides.push("wall");
                c.axis
            } else {
                sides.push("plane");
                surf.downcast_ref::<Plane>().unwrap().normal_dir
            };
            let v = axis.as_ref();
            directions.push([v.x, v.y, v.z]);
        }
        println!(
            "{}",
            json!({"i":r.id,"kinds":sides,"twins":edges,"axes":directions})
        );
    }
}
