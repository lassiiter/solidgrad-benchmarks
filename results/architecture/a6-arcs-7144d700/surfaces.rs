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
                let mut planes = Vec::new();
                for f in t.faces.values() {
                    let Some(plane) = s.geometry.surfaces[f.surface_index]
                        .as_any()
                        .downcast_ref::<Plane>()
                    else {
                        continue;
                    };
                    let n = plane.normal_dir.as_ref();
                    let mut edges = Vec::new();
                    for h in t.loop_half_edges(f.outer_loop) {
                        let a = t.vertices[t.half_edges[h].origin].point;
                        let b = t.vertices[t.half_edge_dest(h)].point;
                        let mut edge = json!({"a":xyz(a),"b":xyz(b),"da":plane.signed_distance(&a),"db":plane.signed_distance(&b)});
                        if let Some(twin) = t.half_edges[h].twin {
                            let other = &t.faces
                                [t.loops[t.half_edges[twin].loop_id.unwrap()].face.unwrap()];
                            if let Some(cyl) = s.geometry.surfaces[other.surface_index]
                                .as_any()
                                .downcast_ref::<CylinderSurface>()
                            {
                                let axis = cyl.axis.as_ref();
                                edge["cyl"] = json!({"center":xyz(cyl.center),"radius":cyl.radius,"axis":[axis.x,axis.y,axis.z],
                                    "steps":other.sketch_arc_steps,"uses":t.loop_len(other.outer_loop),
                                    "shared":t.half_edges[h].edge==t.half_edges[twin].edge && t.half_edges[h].edge.is_some()});
                            }
                        }
                        edges.push(edge);
                    }
                    planes.push(
                        json!({"origin":xyz(plane.origin),"normal":[n.x,n.y,n.z],"edges":edges}),
                    );
                }
                out["planes"] = json!(planes);
                out["split"] = json!(t.split_arc_opening);
                out["clip"] = json!(t.arc_clip.is_some());
            }
        }
        println!("{}", out);
    }
}
