use std::io::{self, BufRead};
use verified_ir::memory::{self, Binding, Kind, Taint};
fn kind(s:&str)->Option<Kind> {
    Some(match s {"external"=>Kind::External,"agent"=>Kind::Agent,
        "owner_fact"=>Kind::OwnerFact,"proposal"=>Kind::Proposal,
        "summary"=>Kind::Summary,"credential"=>Kind::Credential,_=>return None})
}
fn number(s:&str)->Option<u64> {
    if s.is_empty() || !s.bytes().all(|b|b.is_ascii_digit()) || (s.len()>1 && s.starts_with('0')) {return None}
    s.parse().ok()
}
fn digest(s:&str)->Option<[u8;32]> {
    if s.len()!=64 || !s.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)) {return None}
    let mut a=[0;32]; for i in 0..32 { a[i]=u8::from_str_radix(&s[2*i..2*i+2],16).ok()?; } Some(a)
}
fn b(s:&str)->Option<bool>{match s{"0"=>Some(false),"1"=>Some(true),_=>None}}
fn binding(s:&[&str])->Option<Binding> {
    let [scope,epoch,node,hash,payload]=s else{return None};
    Some(Binding{scope:number(scope)?,epoch:number(epoch)?,node:digest(node)?,digest:digest(hash)?,payload:digest(payload)?})
}
fn taint(s:&str)->Option<Taint>{
    let n=number(s)?;if n>7{return None}
    Some(Taint{external:n&1!=0,agent:n&2!=0,derived:n&4!=0})
}
fn bits(t:Taint)->u8{u8::from(t.external)+2*u8::from(t.agent)+4*u8::from(t.derived)}
fn route(line:&str)->Option<String>{
    if line.len()>1024{return None}
    let x:Vec<_>=line.split('\t').collect();
    match x.as_slice(){
      ["G",k,fields @ ..] if fields.len()==13 =>
          Some(if memory::eligible(kind(k)?,binding(&fields[..5])?,binding(&fields[5..10])?,b(fields[10])?,b(fields[11])?,b(fields[12])?) {"allow"}else{"hold"}.into()),
      ["T",k,parents @ ..] if parents.len()<=3 => {
          let k=kind(k)?;let p:Vec<_>=parents.iter().map(|t|taint(t)).collect::<Option<Vec<_>>>()?;
          Some(match memory::admission(k,&p) {None=>"discard".into(),Some(t)=>format!("{}:{}",bits(t),u8::from(memory::factual(k,t)))})
      },
      _=>None
    }
}
fn main(){
    for line in io::stdin().lock().lines(){
        let Ok(l)=line else{std::process::exit(2)};
        match route(&l){Some(v)=>println!("{v}"),None=>std::process::exit(2)}
    }
}
