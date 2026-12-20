use solidgrad_core::{seed::synthesize_single_analytical, Program};
use solidgrad_diff::{evaluate_with_pullback, evaluate_with_sensitivity};
use solidgrad_math::Vec3;
use solidgrad_tessellate::TessellationParams;
#[test]
fn contact() {
    let p = Program::from_json(include_str!("fixtures/fillet_all.json")).unwrap();
    for r in [1.5, 4.99, 4.999, 4.9999, 4.99999, 4.999999, 5., 5.0001] {
        let theta = [10., r];
        let Ok(b) = p.build_with_history(&theta) else {
            println!("limit,{r},build_refused");
            continue;
        };
        let g = b
            .fillet_graph(
                1,
                &TessellationParams {
                    circle_segments: 24,
                    height_segments: 2,
                    ..Default::default()
                },
            )
            .unwrap();
        let body = b.solids()[1].as_brep().unwrap();
        let weights = vec![Vec3::x(); g.plan().nodes.len()];
        let pb = evaluate_with_pullback(body, g.plan(), &weights).unwrap();
        let mut checks = Vec::new();
        for k in 0..2 {
            let s = synthesize_single_analytical(&p, &theta, b.solids(), k, 1e-6)
                .unwrap()
                .0;
            checks.push(evaluate_with_sensitivity(body, g.plan(), &s).is_ok());
            checks.push(pb.contract_checked(&s).is_ok());
        }
        println!("limit,{r},{checks:?},{:?}", g.vjp(&weights).map(|_| ()));
    }
}
