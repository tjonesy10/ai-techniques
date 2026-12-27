#[path="lib.rs"]
mod ir;
use std::io::{self,Read};
fn main() {
    let args: Vec<_>=std::env::args().collect();
    if args.len()!=2 || args[1]!="validate" {eprintln!("usage: verified-ir validate < workflow");std::process::exit(2)}
    let mut raw=Vec::new();
    if io::stdin().take(16_385).read_to_end(&mut raw).is_err(){std::process::exit(2)}
    let Ok(s)=std::str::from_utf8(&raw) else {println!("false\tfalse\tSyntax");return};
    let base=ir::baseline_accepts(s);
    match ir::validate(s) {
        Ok(v)=>{let _=(v.identity(),v.budget());println!("true\t{base}\t{}",v.order().collect::<Vec<_>>().join(","));},
        Err(e)=>println!("false\t{base}\t{e:?}"),
    }
}
