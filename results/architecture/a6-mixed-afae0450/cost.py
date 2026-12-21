"""Generate separate time and requested-heap examples from the A6 allocator."""
from pathlib import Path
d = Path(__file__).parent
examples = Path('crates/solidgrad-core/examples')
allocator = Path('../solidgrad-benchmarks/results/architecture/a6-reverse-9d742691/reverse.rs').read_text()
allocator = allocator[allocator.index('use std::alloc'):allocator.index('#[derive(Serialize)]')].replace('use std::sync::Arc;', '')
base = (d/'trace.rs').read_text().split('        println!("begin')[0]
for label, prefix, measure in [
    ('wall_time', '', '''
        let mut samples = Vec::new();
        for _ in 0..11 {
            let start = std::time::Instant::now();
            let result = std::hint::black_box(p.build_with_history(&input.theta));
            samples.push(start.elapsed().as_nanos());
            assert_eq!(result.is_ok(), ok);
        }
        println!("{}", serde_json::json!({"id":input.id, "ok":ok, "ns":samples}));'''),
    ('wall_heap', allocator, '''
        let base = LIVE.load(Relaxed);
        PEAK.store(base, Relaxed);
        let result = p.build_with_history(&input.theta);
        let peak = PEAK.load(Relaxed);
        let live = LIVE.load(Relaxed);
        assert_eq!(result.is_ok(), ok);
        drop(result);
        let residual = LIVE.load(Relaxed) as i64 - base as i64;
        println!("{}", serde_json::json!({"id":input.id, "ok":ok, "peak":peak-base,
            "live":live as i64-base as i64, "residual":residual}));''')]:
    with (examples / (label+'.rs')).open('x') as f:
        f.write(prefix+base+'        let ok = p.build_with_history(&input.theta).is_ok();\n'+measure+'\n    }\n}\n')
