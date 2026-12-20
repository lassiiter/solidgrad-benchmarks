//! Build the two-node A0 box roundover without tracing. Pass the kernel's
//! fillet_all.json on stdin. Timings in milliseconds exclude drop and lookup.
use serde_json::json;
use solidgrad_core::{Program, ProgramSpec};
use std::{hint::black_box, time::Instant};

fn block<T>(build: impl Fn() -> T, check: impl Fn(&T)) -> Vec<f64> {
    let sample = || {
        let start = Instant::now();
        let value = black_box(build());
        let ms = start.elapsed().as_secs_f64() * 1000.;
        check(&value);
        ms
    };
    for _ in 0..2 {
        sample();
    }
    (0..15).map(|_| sample()).collect()
}

fn main() {
    assert!(!cfg!(feature = "architecture-trace"));
    let spec: ProgramSpec = serde_json::from_reader(std::io::stdin()).unwrap();
    let p = Program::from_spec(spec).unwrap();
    let theta = [10., 1.5];
    let ordinary = || {
        block(
            || p.build_all_solids(&theta).unwrap(),
            |x| assert_eq!(x.len(), 2),
        )
    };
    let recorded = || {
        block(
            || p.build_with_history(&theta).unwrap(),
            |x| {
                assert_eq!(x.solids().len(), 2);
                let h = x.box_fillet(1).unwrap();
                assert_eq!((h.patches().len(), h.trims().len()), (26, 24));
            },
        )
    };
    let mut pairs = Vec::new();
    for i in 0..3 {
        let (a, b) = if i % 2 == 0 {
            (ordinary(), recorded())
        } else {
            let b = recorded();
            (ordinary(), b)
        };
        pairs.push(json!({"ordinary": a, "recorded": b}));
    }
    println!("{}", json!(pairs));
}
