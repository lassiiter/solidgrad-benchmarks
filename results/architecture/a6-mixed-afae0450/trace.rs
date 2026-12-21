use serde::Deserialize;
use solidgrad_core::{Program, ProgramSpec};
use std::io::BufRead;

#[derive(Deserialize)]
struct Input {
    id: String,
    spec: ProgramSpec,
    theta: [f64; 4],
}

fn main() {
    for row in std::io::stdin().lock().lines() {
        let input: Input = serde_json::from_str(&row.unwrap()).unwrap();
        let p = Program::from_spec(input.spec).unwrap();
        println!("begin {}", input.id);
        match p.build_with_history(&input.theta) {
            Ok(_) => println!("end ok"),
            Err(e) => println!("end {e}"),
        }
    }
}
