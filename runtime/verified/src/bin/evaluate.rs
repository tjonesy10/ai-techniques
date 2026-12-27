//! Text fixture CLI; no external tool calls.
#[path="../lib.rs"] mod kernel;
use kernel::evaluator::{evaluate,Request};
use std::io::{self,Read};
fn main(){
    let mut input=String::new();
    if io::stdin().take(2_097_153).read_to_string(&mut input).is_err()||input.len()>2_097_152{std::process::exit(2)}
    let args:Vec<_>=std::env::args().skip(1).collect();
    if args.len()!=1 {std::process::exit(2)}
    let content=std::fs::read_to_string(&args[0]).unwrap_or_default();
    let graph=kernel::validate(&content);
    for line in input.lines(){
        let v:Vec<_>=line.split_ascii_whitespace().collect();
        let [id,tenant,scope,task,rev,model,config,artifact,observation,proposal,verification,approval,grant,current,receipt,acceptance]=v.as_slice() else{std::process::exit(2)};
        let bit=|s:&str|match s{"1"=>true,"0"=>false,_=>std::process::exit(2)};
        let num=|s:&str|s.parse::<u64>().unwrap_or_else(|_|std::process::exit(2));
        let r=Request{tenant,scope,task,revision:num(rev),model,config,artifact,observation,proposal,verification:bit(verification),approval:bit(approval),current_grant:bit(grant),current_revision:num(current),receipt:bit(receipt),acceptance:bit(acceptance)};
        match &graph{
            Ok(g)=>{let t=evaluate(g,&r);println!("{id}\t{}\t{:?}\t{}\t{}\t{}\t{:?}\t{}",t.result,t.phase,t.steps,t.calls,t.units,t.disposition,t.nodes.join(","));}
            Err(e)=>println!("{id}\tadmission:{e:?}"),
        }
    }
}
