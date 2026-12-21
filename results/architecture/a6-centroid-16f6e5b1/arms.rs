// Compare the two angular velocities at each endpoint of a clipped planar tool wall.
// The three placements are constructed by compare.py. All final translations are along X.
use serde::Deserialize;
use serde_json::json;
use solidgrad::solidgrad_booleans::history::Space;
use solidgrad_core::{Capture, NodeOp, Program, ProgramSpec};
use solidgrad_geom::{CylinderSurface, Plane};
use solidgrad_math::Vec3;
use std::sync::Arc;
#[derive(Deserialize)]
struct Row {
    id: String,
    spec: ProgramSpec,
    theta: Vec<f64>,
    scale: f64,
}
fn main() {
    for line in std::io::stdin().lines() {
        let Row {
            id,
            spec,
            theta,
            scale: s,
        } = serde_json::from_str(&line.unwrap()).unwrap();
        let (cut, turn) = (
            spec.nodes
                .iter()
                .position(|op| matches!(op, NodeOp::Difference { .. }))
                .unwrap(),
            spec.nodes
                .iter()
                .position(|op| matches!(op, NodeOp::Rotate { .. }))
                .unwrap(),
        );
        let output = spec.output;
        let program = Arc::new(Program::from_spec(spec).unwrap());
        let cap = Capture::new(program.clone(), theta.clone(), 48, 2, None).unwrap();
        let build = program.build_with_history(&theta).unwrap();
        let slot = build.slot(cut).unwrap();
        let b = build.solids()[output].as_brep().unwrap();
        let spin = build.solids()[turn].as_brep().unwrap();
        let t = &b.topology;
        let u = &spin.topology;
        let z = Vec3::z();
        let omega = z * 1f64.to_radians();
        let [v, mx, my, _] = cap.plate_moments().unwrap();
        let (cx, cy) = (mx / v, my / v);
        let mut lines = vec![];
        let mut circles = vec![];
        let mut predicted = 0.;
        for trim in slot.trims() {
            if trim.face.source.space() != Space::Tool {
                continue;
            }
            let src = &u.faces[trim.face.source.key()];
            let face = &t.faces[trim.face.output.key()];
            let surf = b.geometry.surfaces[face.surface_index].as_any();
            if surf.is::<CylinderSurface>() {
                // Spin about the axis contributes no normal speed. Both maps
                // therefore use the velocity of the source center alone.
                let c = spin.geometry.surfaces[src.surface_index]
                    .as_any()
                    .downcast_ref::<CylinderSurface>()
                    .unwrap();
                let speed = omega.cross(c.center.coords()) / s;
                circles.push(json!({"index":src.surface_index,"velocity":[speed.x,speed.y]}));
                continue;
            }
            let plane = surf.downcast_ref::<Plane>().unwrap();
            let n = -*plane.normal_dir.as_ref();
            let origin = spin.geometry.surfaces[src.surface_index]
                .as_any()
                .downcast_ref::<Plane>()
                .unwrap()
                .origin;
            let pts = u.loop_vertices(src.outer_loop);
            let [p0, p1] = [pts[0], pts[1]].map(|i| u.vertices[i].point.coords());
            let points = t.loop_vertices(face.outer_loop);
            let mut ends: Vec<_> = points
                .iter()
                .map(|i| t.vertices[*i].point)
                .filter(|p| p.z.abs() < 1e-10)
                .collect();
            assert_eq!(ends.len(), 2);
            if (ends[1] - ends[0]).dot(z.cross(n)) < 0. {
                ends.reverse();
            }
            let speed = |k: usize| {
                let a = trim.interval[k];
                let direct =
                    (omega.cross(origin.coords()) + omega.cross(ends[k] - plane.origin)).dot(n) / s;
                let reverse = omega.cross(p0 * (1. - a) + p1 * a).dot(n) / s;
                [direct, reverse]
            };
            let [first, last] = [0, 1].map(speed);
            let mut gap = 0.;
            for sign in [-1., 1.] {
                let q = (1. + sign / 3f64.sqrt()) / 2.;
                let x = ((ends[0].x - cx) * (1. - q) + (ends[1].x - cx) * q) / s;
                let y = ((ends[0].y - cy) * (1. - q) + (ends[1].y - cy) * q) / s;
                let h = 10.;
                let tensor = 0.3 * (y * y + h * h / 12.) - 0.7 * (x * x + h * h / 12.)
                    + 0.4 * (x * x + y * y)
                    + 0.2 * x * y;
                let dv = (first[1] - first[0]) * (1. - q) + (last[1] - last[0]) * q;
                gap += h * (ends[1] - ends[0]).norm() / s * tensor * dv / 2.;
            }
            lines.push(json!({"index":src.surface_index,"interval":trim.interval,"first":first,"last":last,"gap":gap}));
            predicted += gap;
        }
        println!(
            "{}",
            json!({"id":id,"lines":lines,"circles":circles,"predicted":predicted})
        );
    }
}
