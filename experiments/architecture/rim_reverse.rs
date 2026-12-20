//! Time only the rim observation from an existing recorded build. Run as
//! a temporary solidgrad-core release example, without architecture-trace.
//! Input is a map of A0 case names to [program spec, parameter vector].
use serde_json::json;
use solidgrad_core::{Program, ProgramSpec};
use solidgrad_math::Vec3;
use std::{collections::BTreeMap, hint::black_box, time::Instant};

fn sample<T>(f: &impl Fn() -> T) -> Vec<f64> {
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

fn compare<A, B>(a: impl Fn() -> A, b: impl Fn() -> B) -> serde_json::Value {
    let mut runs = Vec::new();
    for i in 0..3 {
        let (local, shared) = if i % 2 == 0 {
            (sample(&a), sample(&b))
        } else {
            let second = sample(&b);
            (sample(&a), second)
        };
        runs.push(json!({"local":local,"shared":shared}));
    }
    json!(runs)
}

fn main() {
    assert!(!cfg!(feature = "architecture-trace"));
    let programs: BTreeMap<String, (ProgramSpec, Vec<f64>)> =
        serde_json::from_reader(std::io::stdin()).unwrap();
    let mut results = BTreeMap::new();
    for (name, (spec, theta)) in programs {
        let output = spec.output;
        let program = Program::from_spec(spec).unwrap();
        let build = program.build_with_history(&theta).unwrap();
        let rules = build.rim_rules(output).unwrap();
        let local: Vec<_> = rules.iter().map(|r| build.bind_rim(r).unwrap()).collect();
        let graph = build.rim_graph(output).unwrap();
        let weights: Vec<Vec<_>> = rules
            .iter()
            .enumerate()
            .map(|(i, r)| {
                (0..r.rim().stations.len())
                    .map(|j| Vec3::new(i as f64 + 0.1, (j as f64).sin(), -0.5))
                    .collect()
            })
            .collect();
        let per_rim = || {
            let mut sum = vec![0.; theta.len()];
            for (r, w) in local.iter().zip(&weights) {
                let pb = r.vjp(w).unwrap();
                for (s, v) in sum.iter_mut().zip(pb.gradient().unwrap()) {
                    *s += v;
                }
            }
            sum
        };
        let whole = || {
            let pb = graph.vjp(&weights).unwrap();
            black_box(pb.gradient().unwrap());
            pb
        };
        let expected = per_rim();
        let actual = whole();
        let g = actual.gradient().unwrap();
        assert_eq!(expected.len(), g.len());
        let mut worst = 0_f64;
        for (a, b) in expected.iter().zip(g) {
            let err = (a - b).abs();
            assert!(err < 1e-9, "{name} {err}");
            worst = worst.max(err);
        }
        let setup = compare(
            || {
                let rs = build.rim_rules(output).unwrap();
                let maps: Vec<_> = rs.iter().map(|r| build.bind_rim(r).unwrap()).collect();
                black_box(&maps);
            },
            || build.rim_graph(output).unwrap(),
        );
        let reverse = compare(per_rim, whole);
        results.insert(
            name,
            json!({"stations":weights.iter().map(Vec::len).sum::<usize>(),
            "parameters":theta.len(),"max_abs_error":worst,"setup_us":setup,"vjp_us":reverse}),
        );
    }
    println!("{}", serde_json::to_string(&results).unwrap());
}
