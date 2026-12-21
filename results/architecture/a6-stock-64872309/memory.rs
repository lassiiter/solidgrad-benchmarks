use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Capture, Program, ProgramSpec};

#[derive(Deserialize)]
struct Row {
    i: usize,
    spec: ProgramSpec,
    theta: Vec<f64>,
}

fn main() {
    for line in std::io::stdin().lines() {
        let Row { i, spec, theta } = serde_json::from_str(&line.unwrap()).unwrap();
        let p = Program::from_spec(spec).unwrap();
        let h = Capture::new(p.into(), theta, 48, 2, None).unwrap();
        let reverse = || {
            h.plate_inertia_pullback([0.3, -0.7, 0.4, -0.2, 0.8, -0.5])
                .unwrap()
        };
        let base = LIVE.load(Relaxed);
        PEAK.store(base, Relaxed);
        drop(reverse());
        let retained = LIVE.load(Relaxed) - base;
        let peak = PEAK.load(Relaxed) - base;
        let cached = measure(reverse);
        drop(h.plate_inertia_jacobian().unwrap());
        let jac = measure(|| h.plate_inertia_jacobian().unwrap());
        println!(
            "{}",
            json!({"i":i,"bind_peak":peak,"retained":retained,"cached":cached,"jac":jac})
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

fn measure<T>(mut f: impl FnMut() -> T) -> usize {
    let base = LIVE.load(Relaxed);
    PEAK.store(base, Relaxed);
    let result = std::hint::black_box(f());
    let peak = PEAK.load(Relaxed);
    drop(result);
    assert_eq!(LIVE.load(Relaxed), base);
    peak - base
}
