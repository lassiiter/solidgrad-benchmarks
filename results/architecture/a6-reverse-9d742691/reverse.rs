//! Isolated A0 work and Rust heap measurements. Run via the architecture driver.
//! The counting allocator lives only in this executable. Never time this build.

use serde::{Deserialize, Serialize};
use solidgrad_core::{trace, Capture, Program, ProgramSpec};
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::Arc;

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

#[derive(Serialize)]
struct Phase {
    work: trace::Work,
    live_bytes: isize,
    peak_bytes: isize,
}

impl Phase {
    // All values are relative to the same pre-capture baseline. Include the
    // retained capture during backward. Drop caller-owned outputs before reading.
    fn finish(base: usize) -> Self {
        let live = LIVE.load(Relaxed);
        let peak = PEAK.swap(live, Relaxed);
        Self {
            work: trace::take(),
            live_bytes: live as isize - base as isize,
            peak_bytes: peak as isize - base as isize,
        }
    }
}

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
        let Case {
            spec,
            theta,
            tag,
            cut,
            split,
        } = serde_json::from_str(&line.unwrap()).unwrap();
        let p = Arc::new(Program::from_spec(spec).unwrap());
        for j in 0..2 {
            trace::take();
            let base = LIVE.load(Relaxed);
            PEAK.store(base, Relaxed);
            let c = Capture::new(p.clone(), theta.clone(), 48, 2, None).unwrap();
            let build = Phase::finish(base);

            let load = [0.3, -0.7, 0.4, -0.2, 0.8, -0.5];
            let v = c.plate_inertia_pullback(load);
            let first = Phase::finish(base);
            let cached = c.plate_inertia_pullback([1.; 6]);
            let repeat = Phase::finish(base);
            if j == 1 {
                let mut rows = vec![];
                for k in 0..6 {
                    let mut w = [0.; 6];
                    w[k] = 1.;
                    rows.push(c.plate_inertia_pullback(w).ok());
                }
                let jac = c.plate_inertia_jacobian().unwrap();
                println!(
                    "{}",
                    serde_json::json!({"tag":tag,"cut":cut,"split":split,"build":build,
                    "first":first,"repeat":repeat,"gradient":v.ok(),"ones":cached.ok(),"rows":rows,"jac":jac})
                );
            }
        }
    }
}
