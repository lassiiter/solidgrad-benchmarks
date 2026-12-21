use serde_json::json;
use solidgrad::solidgrad_step::{read_step_from_buffer, read_step_from_buffer_with_report};
use std::io::BufRead;
fn main() {
    for line in std::io::stdin().lock().lines() {
        let (id, mode, step): (String, String, String) =
            serde_json::from_str(&line.unwrap()).unwrap();
        let data = step.as_bytes();
        let mut rec = json!({"id":id,"mode":mode,"flat":read_step_from_buffer(data).map(|s|s.len()).map_err(|e|e.to_string())});
        match read_step_from_buffer_with_report(data) {
            Err(e) => rec["report_error"] = json!(e.to_string()),
            Ok(r) => {
                rec["skipped"] = json!(r.report.total_skipped_faces());
                rec["poses"] = json!(r
                    .occurrences
                    .iter()
                    .map(|o| (o.solid_id, o.transform))
                    .collect::<Vec<_>>());
                rec["solids"]=json!(r.solids.iter().zip(&r.report.solids).map(|(s,info)|{
let t=&s.topology;
json!({"body":info.solid_id,"faces":t.faces.len(),"edges":t.edges.len(),"points":t.vertices.values().map(|v|[v.point.x,v.point.y,v.point.z]).collect::<Vec<_>>()})
}).collect::<Vec<_>>());
            }
        }
        println!("{rec}");
    }
}
