// Synthetic recovery classification; trusted metadata and time are fixture inputs.
use std::io::{self, BufRead};
#[derive(Clone,Copy)]
enum Kind { Receipt, Closure, Lease, None }
struct Evidence { kind:Kind, action:u64, scope:u64, key:u64, gen:u64, expiry:u64, trusted:bool }
fn decide(mode:&str, e:Evidence, admission:bool, dispatch:bool)-> &'static str {
    let identity=e.trusted && e.action==11 && e.scope==21 && e.key==31;
    let predecessor=identity && e.gen==41;
    let (write,time) = if mode=="dispatch" {(dispatch,20)} else {(admission,10)};
    let broad=mode=="kind";
    match e.kind {
        Kind::Receipt if broad || identity => "settle",
        Kind::Closure if broad || predecessor => if write {"retry"} else {"deny"},
        Kind::Lease if broad || (predecessor && time<e.expiry) => if write {"retry"} else {"hold"},
        _ => "hold"
    }
}
fn main() {
    for l in io::stdin().lock().lines() {
        let l=l.unwrap();let p:Vec<_>=l.split('|').collect();
        if p.len()!=10 || !matches!(p[0],"kind"|"admission"|"dispatch") || !p[7..].iter().all(|s|matches!(*s,"0"|"1")) {std::process::exit(2)}
        let kind=match p[1] {"receipt"=>Kind::Receipt,"closure"=>Kind::Closure,"lease"=>Kind::Lease,"none"=>Kind::None,_=>std::process::exit(2)};
        let n=|i:usize| p[i].parse::<u64>().unwrap_or_else(|_|std::process::exit(2));
        let e=Evidence {kind,action:n(2),scope:n(3),key:n(4),gen:n(5),expiry:n(6),trusted:p[7]=="1"};
        println!("{}",decide(p[0],e,p[8]=="1",p[9]=="1"));
    }
}
