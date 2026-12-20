//! Paired A0 plate and rounded box timings in milliseconds. Install temporarily under
//! solidgrad-core/examples and run without work or allocator instrumentation.
use serde_json::json;
use solidgrad_core::{Capture, Program, ProgramSpec};
use solidgrad_math::Vec3;
use solidgrad_tessellate::TessellationParams;
use std::{collections::BTreeMap, hint::black_box, sync::Arc, time::Instant};

const LOAD: [f64; 4] = [0.3, 0.02, -0.04, 0.07];

fn time<T>(f: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let x = black_box(f());
    (x, start.elapsed().as_secs_f64() * 1000.)
}

fn check(a: &[f64], b: &[f64]) -> f64 {
    assert_eq!(a.len(), b.len());
    let mut worst = 0_f64;
    for (x, y) in a.iter().zip(b) {
        let e = (x - y).abs() / y.abs().max(1.);
        assert!(e < 1e-10, "{x} {y}");
        worst = worst.max(e);
    }
    worst
}

fn block<T>(mut f: impl FnMut() -> T) -> Vec<T> {
    for _ in 0..2 {
        black_box(f());
    }
    (0..15).map(|_| f()).collect()
}

fn paired<T: serde::Serialize>(
    reference: impl Fn() -> T,
    mut recorded: impl FnMut() -> T,
) -> Vec<serde_json::Value> {
    let mut pairs = Vec::new();
    for i in 0..3 {
        let (a, b) = if i % 2 == 0 {
            (block(&reference), block(&mut recorded))
        } else {
            let b = block(&mut recorded);
            (block(&reference), b)
        };
        pairs.push(json!({"capture":a,"recorded":b}));
    }
    pairs
}

fn main() {
    assert!(!cfg!(feature = "architecture-trace"));
    let programs: BTreeMap<String, (ProgramSpec, Vec<f64>)> =
        serde_json::from_reader(std::io::stdin()).unwrap();
    let mut results = BTreeMap::new();
    let params = TessellationParams {
        circle_segments: 24,
        height_segments: 2,
        ..Default::default()
    };
    for (name, (spec, theta)) in programs {
        let output = spec.output;
        let program = Arc::new(Program::from_spec(spec).unwrap());
        let baseline = Capture::new(program.clone(), theta.clone(), 24, 2, None).unwrap();
        let w: Vec<[f64; 3]> = (0..baseline.positions().len())
            .map(|i| [0, 1, 2].map(|j| (((3 * i + j) as f64) * 0.37).cos()))
            .collect();
        let weights: Vec<_> = w.iter().map(|&[x, y, z]| Vec3::new(x, y, z)).collect();
        let mesh = baseline.backward(&w, 1e-6).unwrap().0;
        if matches!(
            program.spec().nodes[output],
            solidgrad_core::NodeOp::Fillet { .. }
        ) {
            let mut worst = 0_f64;
            let recorded = || {
                let (build, build_ms) = time(|| program.build_with_history(&theta).unwrap());
                let (graph, capture) = time(|| build.fillet_graph(output, &params).unwrap());
                let backward = || graph.vjp(&weights).unwrap();
                let (a, first) = time(backward);
                let (b, cached) = time(backward);
                worst = worst.max(check(&a, &mesh)).max(check(&b, &mesh));
                [build_ms, capture, first, cached]
            };
            let reference = || {
                let cap = Capture::new(program.clone(), theta.clone(), 24, 2, None).unwrap();
                let backward = || cap.backward(&w, 1e-6).unwrap().0;
                let (a, first) = time(backward);
                let (b, cached) = time(backward);
                check(&a, &mesh);
                check(&b, &mesh);
                [cap.build_ms(), cap.capture_ms(), first, cached]
            };
            let pairs = paired(reference, recorded);
            results.insert(name, json!({"pairs":pairs,"max_scaled_error":worst}));
            continue;
        }
        let rows = baseline.plate_moments_jacobian().unwrap();
        let add = |mut g: Vec<f64>, rates: Vec<[f64; 4]>| {
            for (v, row) in g.iter_mut().zip(rates) {
                *v += row.into_iter().zip(LOAD).map(|(a, b)| a * b).sum::<f64>();
            }
            g
        };
        let combined = add(mesh.clone(), rows.clone());
        let mut worst = 0_f64;
        let recorded = || {
            let (build, build_ms) = time(|| program.build_with_history(&theta).unwrap());
            let (graph, capture) = time(|| build.mesh_graph(output, &params).unwrap());
            let backward = || graph.vjp(&weights).unwrap().gradient().unwrap().to_vec();
            let (a, first) = time(backward);
            let (b, cached) = time(backward);
            let (jac, jacobian) = time(|| {
                let plate = build.plate_graph(output).unwrap();
                let mut jac = vec![[0.; 4]; theta.len()];
                for i in 0..4 {
                    let mut load = [0.; 4];
                    load[i] = 1.;
                    let pb = plate.vjp(load).unwrap();
                    for (row, &g) in jac.iter_mut().zip(pb.gradient().unwrap()) {
                        row[i] = g;
                    }
                }
                jac
            });
            let (g, joint) = time(|| {
                graph
                    .with_moments()
                    .unwrap()
                    .vjp(&weights, LOAD)
                    .unwrap()
                    .gradient()
                    .unwrap()
                    .to_vec()
            });
            assert_eq!(graph.plan().triangles, baseline.triangles());
            assert_eq!(graph.plan().base_positions.len(), w.len());
            for (q, r) in graph.plan().base_positions.iter().zip(baseline.positions()) {
                assert_eq!([q.x, q.y, q.z], *r);
            }
            worst = worst
                .max(check(&a, &mesh))
                .max(check(&b, &mesh))
                .max(check(&g, &combined));
            for (x, y) in jac.iter().zip(&rows) {
                worst = worst.max(check(x, y));
            }
            [build_ms, capture, first, cached, jacobian, joint]
        };
        let reference = || {
            let cap = Capture::new(program.clone(), theta.clone(), 24, 2, None).unwrap();
            let backward = || cap.backward(&w, 1e-6).unwrap().0;
            let (a, first) = time(backward);
            let (b, cached) = time(backward);
            let (_, jacobian) = time(|| cap.plate_moments_jacobian().unwrap());
            let (g, joint) = time(|| add(backward(), cap.plate_moments_jacobian().unwrap()));
            check(&a, &mesh);
            check(&b, &mesh);
            check(&g, &combined);
            [
                cap.build_ms(),
                cap.capture_ms(),
                first,
                cached,
                jacobian,
                joint,
            ]
        };
        let pairs = paired(reference, recorded);
        results.insert(name, json!({"pairs":pairs,"max_scaled_error":worst}));
    }
    println!("{}", serde_json::to_string(&results).unwrap());
}
