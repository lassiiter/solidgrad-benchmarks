from pathlib import Path
d=Path(__file__).parent
s=(d/'probe.rs').read_text()
prefix=s[:s.index('    let fresh=')].replace("    let cap=", "    let capture=||Capture::new(p.clone(),theta.clone(),n,2,None).unwrap();\n    let cap=")
prefix=prefix[:prefix.index('use solidgrad_tessellate')]+prefix[prefix.index('use std::sync::Arc;'):]
prefix+="""
    let positions=||cap.evaluate_frozen_at(&edit);
    let normals=||cap.evaluate_frozen_normals_at(&edit);
    let fresh=||Capture::new(p.clone(),edit.clone(),n,2,None).unwrap();
    let w=vec![[0.3,0.7,-0.4];cap.positions().len()];
    let reverse=||cap.backward(&w,1e-6).unwrap();
    let ok=positions().is_ok();
    assert_eq!(normals().is_ok(),ok);
    fresh();
    reverse();
    let a=measure(capture);
    let b=measure(positions);
    let c=measure(normals);
    let f=measure(fresh);
    let r=measure(reverse);
    println!("{}",json!({"id":id,"n":n,"gap":gap,"ok":ok,"capture":a,"positions":b,"normals":c,"fresh":f,"cached":r}));
}
}
"""
measure="""
fn measure<T>(mut f:impl FnMut()->T)->Vec<u128>{
  (0..11).map(|_|{
    let start=std::time::Instant::now();
    let _value=std::hint::black_box(f());
    start.elapsed().as_nanos()
  }).collect()
}
"""
(d/'time.rs').write_text(prefix+measure)
alloc=Path('../solidgrad-benchmarks/results/architecture/a6-reverse-9d742691/reverse.rs').read_text()
alloc=alloc[alloc.index('use std::alloc'):alloc.index('#[derive(Serialize)]')].replace('use std::sync::Arc;', '')
measure="""
fn measure<T>(mut f:impl FnMut()->T)->usize {
    let base=LIVE.load(Relaxed);
    PEAK.store(base,Relaxed);
    let result=std::hint::black_box(f());
    let peak=PEAK.load(Relaxed);
    drop(result);
    assert_eq!(LIVE.load(Relaxed),base);
    peak-base
}
"""
(d/'heap.rs').write_text(prefix+alloc+measure)
