"""Temporary allocator snapshots. Run in an idle disposable checkout."""
from pathlib import Path
import subprocess, sys
d=Path(__file__).parent
root=Path('crates/solidgrad-core/src')
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def mark(s,needle,n):
    return once(s,needle,'crate::trace::memory('+str(n)+');\n        '+needle)
src={p:(root/p).read_text() for p in ['diff.rs','diff/slot_replay.rs','trace.rs']}
patched=src.copy()
patched['trace.rs']+="""
pub static MARK: std::sync::OnceLock<fn(usize)> = std::sync::OnceLock::new();
pub(crate) fn memory(i:usize){ MARK.get().unwrap()(i); }
"""
s=src['diff.rs']
s=mark(s,'let points = match evaluate_plan(brep, &self.plan)',2)
s=mark(s,'if normals {\n                let values = evaluate_corner_normals_at',5)
s=mark(s,'Ok(values.iter().map(|n| [n.x, n.y, n.z]).collect())',6)
if sys.argv[1]=='old':
    s=mark(s,'let ordinary;',0)
else:
    s=mark(s,'let rails = catch_unwind(AssertUnwindSafe(|| self.edited_rails(',0)
    s=mark(s,'let solid = build.into_solids()',1)
patched['diff.rs']=s
s=src['diff/slot_replay.rs']
if sys.argv[1]=='old':
    s=mark(s,'if old != new',1)
s=mark(s,'let check = capture_plan(out, &params)',3)
s=mark(s,'replay(&self.plan, out, &check)',4)
patched['diff/slot_replay.rs']=s
header=(d/'heap.rs').read_text()
body=header[:header.index('    let capture=')]+"""
    let cap=Capture::new(p.clone(),theta.clone(),n,2,None).unwrap();
    solidgrad_core::trace::MARK.get_or_init(||sample);
    let pos=||cap.evaluate_frozen_at(&edit);
    let normal=||cap.evaluate_frozen_normals_at(&edit);
    let _=pos();
    let _=normal();
    let x=record(pos);
    let y=record(normal);
    println!("{}",json!({"id":id,"n":n,"gap":gap,"positions":x,"normals":y}));
}
}
"""+header[header.index('use std::alloc'):header.index('fn measure<')]+"""
static BASE:AtomicUsize=AtomicUsize::new(0);
static SAMPLES:[AtomicUsize;16]=[const{AtomicUsize::new(0)};16];
fn sample(i:usize) {
    let live=LIVE.load(Relaxed);
    SAMPLES[2*i].store(live,Relaxed);
    SAMPLES[2*i+1].store(PEAK.swap(live,Relaxed),Relaxed);
}
fn record<T>(mut f:impl FnMut()->Result<T,solidgrad_core::CoreError>)->serde_json::Value {
    solidgrad_core::trace::take();
    for v in &SAMPLES{v.store(0,Relaxed)}
    let base=LIVE.load(Relaxed);
    PEAK.store(base,Relaxed);
    let result=std::hint::black_box(f());
    sample(7);
    let ok=result.is_ok();
    drop(result);
    assert_eq!(LIVE.load(Relaxed),base);
    let work=solidgrad_core::trace::take();
    assert_eq!(work.full_builds,1);
    let mut row=json!({"ok":ok,"work":work});
    for (i,k) in ["build","rails","ready","recapture","fresh","points","normal","return"].iter().enumerate(){
        let v=SAMPLES[2*i].load(Relaxed);
        if v!=0{row[*k]=json!([v-base,SAMPLES[2*i+1].load(Relaxed)-base])}
    }
    row
}
"""
(d/'profile.rs').write_text(body.replace('static BASE:AtomicUsize=AtomicUsize::new(0);',''))
try:
    for p,s in patched.items():(root/p).write_text(s)
    subprocess.run(['bash',str(d/'build.sh'),'profile',sys.argv[1]+'-profile','--features','architecture-trace'],check=True)
finally:
    for p,s in src.items():
        assert (root/p).read_text()==patched[p]
        (root/p).write_text(s)
