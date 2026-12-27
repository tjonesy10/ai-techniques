// Pure local recovery policy; caller supplies evidence and current grants.
use std::io::{self, BufRead};

enum Evidence { Receipt, ClosedAbsent, Unknown }
fn decide(mode: &str, evidence: Evidence, retained: bool, write: bool, stable_live: bool) -> &'static str {
    match mode {
        "cached" => if retained { "settle" } else { "retry_new" },
        "stable" => if retained { "settle" } else if write { "retry_same" } else { "hold" },
        "guarded" => match evidence {
            Evidence::Receipt => "settle",
            Evidence::ClosedAbsent => if write { "retry_same" } else { "deny" },
            Evidence::Unknown => if write && stable_live { "retry_same" } else { "hold" },
        },
        _ => "invalid",
    }
}
fn main() {
    for line in io::stdin().lock().lines() {
        let line=line.unwrap();
        let v: Vec<_>=line.split('|').collect();
        if v.len()!=5 || !v[2..].iter().all(|s| matches!(*s,"0"|"1")) { std::process::exit(2) }
        let e=match v[1]{"receipt"=>Evidence::Receipt,"closed_absent"=>Evidence::ClosedAbsent,"unknown"=>Evidence::Unknown,_=>std::process::exit(2)};
        let out=decide(v[0],e,v[2]=="1",v[3]=="1",v[4]=="1");
        if out=="invalid"{std::process::exit(2)}
        println!("{out}");
    }
}
