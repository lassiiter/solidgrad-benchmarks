from pathlib import Path

src=Path("crates/solidgrad-core/examples/architecture_trace.rs").read_text()
print(src[:src.index('#[derive(Deserialize)]')].replace('CoreError, ', ''))
print(src[src.index('#[derive(Serialize)]'):src.index('#[derive(Serialize)]\nstruct Sample')])
print("""
#[derive(Deserialize)]
struct Case {
    spec: ProgramSpec,
    theta: Vec<f64>,
    tag: String,
    cut: bool,
    split: bool,
}

fn main() {
    for line in std::io::stdin().lines() {
        let Case {spec, theta, tag, cut, split} = serde_json::from_str(&line.unwrap()).unwrap();
        let p = Arc::new(Program::from_spec(spec).unwrap());
        for j in 0..2 {
            trace::take();
            let base = LIVE.load(Relaxed);
            PEAK.store(base,Relaxed);
            let c = Capture::new(p.clone(),theta.clone(),48,2,None).unwrap();
            let build = Phase::finish(base);
            let y = c.plate_inertia().unwrap();
            let jac = c.plate_inertia_jacobian().unwrap();
            let rate = Phase::finish(base);
            if j==1 {
                println!("{}", serde_json::json!({"tag":tag,"cut":cut,"split":split,"build":build,
                    "rate":rate,"values":y,"jac":jac,"v":c.positions().len(),"f":c.triangles().len()}));
            }
        }
    }
}""")
