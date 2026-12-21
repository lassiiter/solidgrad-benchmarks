use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Capture, Program, ProgramSpec};
use solidgrad_geom::CylinderSurface;
use std::sync::Arc;
#[derive(Deserialize)]
struct Row {
    i: usize,
    spec: ProgramSpec,
    theta: Vec<f64>,
}
fn main() {
    for line in std::io::stdin().lines() {
        let Row { i, spec, theta } = serde_json::from_str(&line.unwrap()).unwrap();
        let output = spec.output;
        let program = Arc::new(Program::from_spec(spec).unwrap());
        let result = program.build_with_history(&theta).unwrap();
        let b = result.solids()[output].as_brep().unwrap();
        let t = &b.topology;
        let mut rails = Vec::new();
        let mut min_length = f64::MAX;
        for (h, edge) in t.half_edges.iter() {
            let twin = edge.twin.unwrap();
            assert_eq!(t.half_edges[twin].twin, Some(h));
            assert_eq!(t.half_edges[twin].origin, t.half_edge_dest(h));
            let delta = t.vertices[edge.origin].point - t.vertices[t.half_edge_dest(h)].point;
            min_length = min_length.min(delta.norm());
        }
        for f in t.faces.values() {
            if let Some(c) = b.geometry.surfaces[f.surface_index]
                .as_any()
                .downcast_ref::<CylinderSurface>()
            {
                let mut gaps = Vec::new();
                for h in t.loop_half_edges(f.outer_loop) {
                    let d = t.vertices[t.half_edges[h].origin].point
                        - t.vertices[t.half_edge_dest(h)].point;
                    if d.norm() > 5.0 {
                        gaps.push(d.cross(*c.axis.as_ref()).norm());
                    }
                }
                assert_eq!(gaps.len(), 2);
                rails.push(json!({"steps":f.sketch_arc_steps,"len":t.loop_len(f.outer_loop),"axis_residual":gaps}));
            }
        }
        let mut costs = Vec::new();
        for n in [48, 128] {
            let make = || Capture::new(program.clone(), theta.clone(), n, 2, None).unwrap();
            drop(make());
            let base = LIVE.load(Relaxed);
            PEAK.store(base, Relaxed);
            let h = make();
            costs.push(json!({"n":n,"peak":PEAK.load(Relaxed)-base,"live":LIVE.load(Relaxed)-base,"nodes":h.positions().len()}));
            drop(h);
        }
        println!(
            "{}",
            json!({"i":i,"split":t.split_arc_opening,"min":min_length,"rails":rails,"halfedges":t.half_edges.len(),"heap":costs})
        );
    }
}
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

struct CountingSystem;

#[global_allocator]
static ALLOCATOR: CountingSystem = CountingSystem;
static LIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);

fn add(size: usize) {
    let old = LIVE.fetch_add(size, Relaxed);
    PEAK.fetch_max(old.wrapping_add(size), Relaxed);
}

// SAFETY: All calls forward the original arguments to System. No allocation,
// locking or panicking is permitted in the accounting code. Count logical
// requested bytes, excluding allocator overhead and realloc's internal copies.
unsafe impl GlobalAlloc for CountingSystem {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let p = unsafe { System.alloc(layout) };
        if !p.is_null() {
            add(layout.size());
        }
        p
    }

    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
        let p = unsafe { System.alloc_zeroed(layout) };
        if !p.is_null() {
            add(layout.size());
        }
        p
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        LIVE.fetch_sub(layout.size(), Relaxed);
        unsafe { System.dealloc(ptr, layout) }
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        let p = unsafe { System.realloc(ptr, layout, size) };
        if !p.is_null() {
            if size > layout.size() {
                add(size - layout.size());
            } else {
                LIVE.fetch_sub(layout.size() - size, Relaxed);
            }
        }
        p
    }
}
