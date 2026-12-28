//! Local development adapter, NOT an authentication or network endpoint.
use std::io::{self, BufRead};
use verified_ir::receipt::{Binding, Receipt, ReadGrant, Decision, release};
fn num(s:&str)->Result<u64,()> {
    if s.is_empty() || !s.bytes().all(|b|b.is_ascii_digit()) || (s.len()>1&&s.starts_with('0')) {return Err(())}
    s.parse().map_err(|_|())
}
fn positive(s:&str)->Result<u64,()> {let n=num(s)?; if n==0 {Err(())} else {Ok(n)}}
fn boolean(s:&str)->Result<bool,()> {match s {"0"=>Ok(false),"1"=>Ok(true),_=>Err(())}}
fn digest(s:&str)->Result<[u8;32],()> {
    if s.len()!=64 || !s.bytes().all(|b|b.is_ascii_digit() || (b'a'..=b'f').contains(&b)) {return Err(())}
    let mut d=[0;32];
    for (i,x) in d.iter_mut().enumerate(){*x=u8::from_str_radix(&s[2*i..2*i+2],16).map_err(|_|())?;}
    Ok(d)
}
fn binding(v:&[&str])->Result<Binding,()> {
    if v.len()!=4{return Err(())}
    Ok(Binding{provider:positive(v[0])?,scope:positive(v[1])?,key:positive(v[2])?,payload:digest(v[3])?})
}
fn receipt(v:&[&str])->Result<Receipt,()> {
    if v.len()!=5{return Err(())}
    Ok(Receipt{binding:binding(&v[..4])?,effect:num(v[4])?})
}
fn parse(line:&str)->Result<Decision,()> {
    let v:Vec<_>=line.split('\t').collect();
    if v.len()!=18{return Err(())}
    let expected=binding(&v[..4])?;
    let actor=positive(v[4])?; let rev=num(v[5])?;
    let grant=ReadGrant{scope:positive(v[6])?,key:positive(v[7])?,actor:positive(v[8])?,revision:num(v[9])?,allowed:boolean(v[10])?};
    let observed=receipt(&v[11..16])?;
    let auth=boolean(v[16])?;
    let prior=if v[17]=="-" {None} else {Some(receipt(&v[17].split(':').collect::<Vec<_>>())?)};
    Ok(release(expected,actor,rev,grant,observed,auth,prior))
}
fn main(){
    for line in io::stdin().lock().lines(){
        match line.ok().and_then(|s|parse(&s).ok()){
            Some(d)=>println!("{}",match d {Decision::HoldRead=>"hold_read",Decision::InvalidEvidence=>"invalid_evidence",Decision::Conflict=>"conflict",Decision::First=>"first",Decision::Replay=>"replay"}),
            None=>{eprintln!("invalid receipt gate envelope");std::process::exit(2)}
        }
    }
}
