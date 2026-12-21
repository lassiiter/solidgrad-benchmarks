"""Instrument a clean disposable kernel checkout. Keep every validation guard."""
from pathlib import Path

root = Path("crates/solidgrad-booleans/src")


def insert(file, marker, extra):
    p = root / file
    s = p.read_text()
    assert s.count(marker) == 1, marker
    p.write_text(s.replace(marker, extra + "\n" + marker))


insert("arc_opening/tangent.rs", "                if !d.is_finite() || d < -CLEAR {", """
                if d < -CLEAR {
                    println!("outside {} {}", d, arc.is_some());
                }""")
insert("pipeline.rs", "    let mut splits_a: HashMap<FaceId, FaceSplits> = HashMap::new();", """
    fn dump(label: &str, s: &BRepSolid, keep: &[FaceId]) {
        let t = &s.topology;
        for (id, f) in &t.faces {
            let kind = s.geometry.surfaces[f.surface_index].surface_type();
            for (index, ring) in std::iter::once(f.outer_loop).chain(f.inner_loops.iter().copied()).enumerate() {
                let data: Vec<_> = t.loop_half_edges(ring).map(|h| {
                    let edge = &t.half_edges[h];
                    let p = t.vertices[edge.origin].point;
                    [p.x, p.y, p.z, if edge.twin.is_none() {0.} else {1.}]
                }).collect();
                println!("wire {label} {id:?} {} {kind:?} {} {index} {data:?}",
                    f.surface_index, keep.contains(&id));
            }
        }
    }
    dump("stock", solid_a, &[]);
    dump("tool", solid_b, &[]);""")
insert("pipeline.rs", '    debug_bool!("Faces of A to split: {}", splits_a.len());', """
    for (label, splits) in [("stock", &splits_a), ("tool", &splits_b)] {
        for (key, cuts) in splits {
            for (_, a, b) in cuts {
                println!("split {label} {key:?} {:?}", [a.x, a.y, a.z, b.x, b.y, b.z]);
            }
        }
    }""")
insert("pipeline.rs", "    let mut result = sew::sew_split_faces(", """
    dump("stock_pieces", &a, &keep_a);
    dump("tool_pieces", &b, &keep_b);""")
insert("pipeline.rs", "    if let Some(c) = crossing {", """
    dump("sewn", &result, &[]);""")
insert("api.rs", "        // A sketch can be either operand. Generic sewing can leave", """
        println!("report {} {} {} {} {}", report.open_edges, report.overused_edges,
            report.missed_cut, brep.topology.split_arc_opening, report.faces);""")
