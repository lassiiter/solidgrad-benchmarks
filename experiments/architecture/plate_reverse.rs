//! Incremental cost of weighted gradients on a retained capture or graph.
//! Run as a temporary release example of solidgrad-core without tracing.
use serde_json::json;
use solidgrad_core::{Capture, Program, ProgramSpec};
use solidgrad_math::Vec3;
use std::{collections::BTreeMap, hint::black_box, sync::Arc, time::Instant};

fn sample(f: &impl Fn() -> Vec<f64>) -> Vec<f64> {
    for _ in 0..2 {
        black_box(f());
    }
    (0..15)
        .map(|_| {
            let start = Instant::now();
            for _ in 0..12 {
                black_box(f());
            }
            start.elapsed().as_secs_f64() * 1e6 / 12.
        })
        .collect()
}

fn paired(a: impl Fn() -> Vec<f64>, b: impl Fn() -> Vec<f64>) -> serde_json::Value {
    let (x, y) = (a(), b());
    assert_eq!(x.len(), y.len());
    let mut worst = 0_f64;
    for (u, v) in x.into_iter().zip(y) {
        let e = (u - v).abs();
        assert!(e < 1e-9, "{u} {v}");
        worst = worst.max(e);
    }
    let mut runs = Vec::new();
    for i in 0..3 {
        let (baseline, shared) = if i % 2 == 0 {
            (sample(&a), sample(&b))
        } else {
            let second = sample(&b);
            (sample(&a), second)
        };
        runs.push(json!({"baseline":baseline,"shared":shared}));
    }
    json!({"max_abs_error":worst,"runs_us":runs})
}

fn main() {
    assert!(!cfg!(feature = "architecture-trace"));
    let programs: BTreeMap<String, (ProgramSpec, Vec<f64>)> =
        serde_json::from_reader(std::io::stdin()).unwrap();
    let mut results = BTreeMap::new();
    for (name, (spec, theta)) in programs {
        let output = spec.output;
        let program = Arc::new(Program::from_spec(spec).unwrap());
        let cap = Capture::new(program.clone(), theta.clone(), 24, 2, None).unwrap();
        let build = program.build_with_history(&theta).unwrap();
        let plate = build.plate_graph(output).unwrap();
        let joint = plate.with_rims().unwrap();
        let rims = build.rim_graph(output).unwrap();
        let weights: Vec<Vec<_>> = joint
            .rules()
            .iter()
            .enumerate()
            .map(|(i, r)| {
                (0..r.rim().stations.len())
                    .map(|j| Vec3::new(i as f64 + 0.1, (j as f64).sin(), -0.5))
                    .collect()
            })
            .collect();
        let load = [0.2, 0.1, -0.04, 0.15];
        let legacy = || {
            cap.plate_moments_jacobian()
                .unwrap()
                .into_iter()
                .map(|row| row.into_iter().zip(load).map(|(x, y)| x * y).sum())
                .collect()
        };
        let moments = || plate.vjp(load).unwrap().gradient().unwrap().to_vec();
        let separate = || {
            let mut sum = moments();
            let pb = rims.vjp(&weights).unwrap();
            for (v, g) in sum.iter_mut().zip(pb.gradient().unwrap()) {
                *v += g;
            }
            sum
        };
        let combined = || {
            joint
                .vjp(load, &weights)
                .unwrap()
                .gradient()
                .unwrap()
                .to_vec()
        };
        results.insert(name,json!({"parameters":theta.len(),"moments":paired(legacy,moments),"mixed":paired(separate,combined)}));
    }
    println!("{}", serde_json::to_string(&results).unwrap());
}
