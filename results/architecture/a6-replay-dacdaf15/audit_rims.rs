use serde::Deserialize;
use serde_json::json;
use solidgrad_core::{Capture,Program,ProgramSpec};
use solidgrad_tessellate::{frozen::{capture_plan,evaluate_plan,NodeRecipe::*,FrozenPlan,FrozenError},TessellationParams};
use std::sync::Arc;

#[derive(Deserialize)]
struct Edit {spec:ProgramSpec,theta:Vec<f64>, edit:Vec<f64>, id:String, n:u32, gap:f64}

fn main(){
for line in std::io::stdin().lines(){
    let Edit {spec,theta,edit,id,n,gap}=serde_json::from_str(&line.unwrap()).unwrap();
    let p=Arc::new(Program::from_spec(spec).unwrap());
    let cap=Capture::new(p.clone(),theta.clone(),n,2,None).unwrap();
    let fresh=Capture::new(p.clone(),edit.clone(),n,2,None).unwrap();
    let opts=TessellationParams{circle_segments:n,height_segments:2,..Default::default()};
    let a=p.build_brep(&theta).unwrap();
    let b=p.build_brep(&edit).unwrap();
    let get=|t:&[f64]|{
       let h=p.build_with_history(t).unwrap();
       let i=p.spec().output-1;
       let history=h.slot(i).unwrap();
       history.trims().iter().map(|s| json!([format!("{:?}",s.face.source.space()),format!("{:?}",s.face.source.key()),format!("{:?}",s.face.output.key()),s.interval])).collect::<Vec<_>>()
    };
    let plan=capture_plan(&a,&opts).unwrap();
    let new=capture_plan(&b,&opts).unwrap();
    let trace=match evaluate_plan(&b,&plan){
        Ok(_)=>json!({"ok":true}),
        Err(FrozenError::CorrespondenceLost{node,distance})=>json!({"node":node,"distance":distance,"recipe":format!("{:?}",plan.nodes[node]),"base":format!("{:?}",plan.base_positions[node]),"new":format!("{:?}",new.base_positions.get(node))}),
        Err(e)=>json!({"error":e.to_string()})
    };
    let describe=|plan:&FrozenPlan|{
        let mut counts=std::collections::BTreeMap::new();
        for r in &plan.nodes{
            let k=match r {TopoVertex{..}=>"vertex",Boundary{..}=>"boundary",Ruling{..}=>"ruling",SurfaceUv{..}=>"uv",CylinderFan{..}=>"fan",_=>"other"};
            *counts.entry(k).or_insert(0)+=1;
        }
        for s in plan.rim_samples(){let s=s.unwrap();*counts.entry(if s.sweep_sign!=0{"sketch"}else if s.pair.is_some(){"paired"}else{"rim"}).or_insert(0)+=1;}
        counts
    };
    let rms=|plan:&FrozenPlan|plan.rim_samples().map(|s|{let s=s.unwrap();(s.node,s.wall,s.ends,s.fraction,s.sweep_sign,s.pair.is_some())}).collect::<Vec<_>>();
    let differences:Vec<_>=plan.rim_samples().zip(new.rim_samples()).filter_map(|(a,b)|{
        let (a,b)=(a.unwrap(),b.unwrap());
        (a!=b).then(||format!("{a:?} -> {b:?}"))
    }).collect();
    let mut same=true;
    for (a,b) in plan.nodes.iter().zip(&new.nodes){
        same &= match (a,b){
            (Boundary{face_a:x,face_b:y,..},Boundary{face_a:u,face_b:v,..})=> (x,y)==(u,v),
            _=>a==b,
        }
    }
    let shift=plan.base_positions.iter().zip(&new.base_positions).map(|(p,q)|(*p-*q).norm()).fold(0f64,f64::max);
    println!("{}",json!({"id":id,"n":n,"gap":gap,"trace":trace,"same":cap.same_mesh_layout(&fresh),"differences":differences.len(),"first":differences.first(),"recipe":same,"rims":rms(&plan)==rms(&new),"counts":describe(&plan),"counts_new":describe(&new),"shift":shift,"base":get(&theta),"edit":get(&edit)}));
}
}
