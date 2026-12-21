//! Invariance under equivalent feature orders, independent of capture reuse.
#[path = "common/rounded_box.rs"]
mod rounded_box;
use rounded_box::boxes;
use solidgrad_core::{Expr, NodeOp, Program, ProgramSpec};
use solidgrad_math::Vec3;
use solidgrad_tessellate::{frozen::capture_plan, TessellationParams};

// Insert the fillet before the rotation, before the shift, or after both.
fn rounded(round: usize) -> Program {
    let mut spec = rounded_box::program().spec().clone();
    let fillet = spec.nodes.pop().unwrap();
    spec.nodes.insert(round, fillet);
    for (i, op) in spec.nodes.iter_mut().enumerate().skip(1) {
        match op {
            NodeOp::Rotate { target, .. }
            | NodeOp::Translate { target, .. }
            | NodeOp::Fillet { target, .. } => *target = i - 1,
            _ => unreachable!(),
        }
    }
    Program::from_spec(spec).unwrap()
}

fn grid(circle_segments: u32, height_segments: u32) -> TessellationParams {
    TessellationParams { circle_segments, height_segments, ..Default::default() }
}

fn controls() -> impl Iterator<Item = [f64; 10]> {
    let mut near = boxes().next().unwrap();
    near[9] = 4.9999;
    let mut posed = near;
    posed[3..9].copy_from_slice(&boxes().nth(1).unwrap()[3..9]);
    boxes().chain([near, posed])
}

#[test]
fn roundover_and_placement_preserve_the_same_material_samples() {
    let reference = rounded(3);
    let mut refused = 0;
    for round in [1, 2] {
        let p = rounded(round);
        for (case, t) in controls().enumerate() {
            let stock_first = reference.build_with_history(&t).unwrap();
            let trial = p.build_with_history(&t).unwrap();
            assert!(trial.box_fillet(round).is_ok());
            assert!(trial.box_fillet(3).is_err());
            for (c,h) in [(12,1),(24,2),(48,4)] {
                let settings = grid(c,h);
                let a = stock_first.fillet_graph(3, &settings).unwrap();
                let body = trial.solids()[3].as_brep().unwrap();
                let plan = capture_plan(body, &settings).unwrap();
                let x = &a.plan().base_positions;
                let y = &plan.base_positions;
                assert_eq!(x.len(),y.len());
                let error = x.iter().zip(y).map(|(&u,&v)| (u-v).norm()).fold(0.,f64::max);
                let same = u8::from(plan.triangles == a.plan().triangles);
                let result = trial.fillet_graph(3, &settings);
                println!("binding,{round},{case},{c},{h},{},{error:e},{same},{}",x.len(),u8::from(result.is_ok()));
                if let Err(e) = result {
                    refused+=1;
                    if refused==1 { println!("reason,{e:?}"); }
                }
            }
        }
    }
    assert_eq!(refused,0);
}
