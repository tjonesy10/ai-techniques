//! Strict line adapter for development correspondence. Not a network service.
use std::io::{self, BufRead};
use verified_ir::analytics::{classify, Decision, Metric, Reason, Scope, Spec};
fn parse_spec(s:&str)->Result<Spec,()> {
    let (scope,metric)=s.split_once(':').ok_or(())?;
    let scope=match scope {"?"=>None,"north"=>Some(Scope::North),"south"=>Some(Scope::South),_=>return Err(())};
    let metric=match metric {"units"=>Metric::Units,"amount"=>Metric::Amount,"count"=>Metric::Count,_=>return Err(())};
    Ok(Spec{scope,metric})
}
fn parse(line:&str)->Result<Decision,()> {
    let (rev,specs)=line.split_once('\t').ok_or(())?;
    let source=if rev=="?"{None}else{
        if rev.is_empty()||!rev.bytes().all(|x|x.is_ascii_digit()){return Err(())}
        let n=rev.parse::<u64>().map_err(|_|())?;
        if n==0{return Err(())}
        Some(n)
    };
    let mut active=Vec::new();
    if !specs.is_empty() {
        for spec in specs.split(',') {
            let spec=parse_spec(spec)?;
            if active.contains(&spec){return Err(())}
            active.push(spec);
        }
    }
    Ok(classify(&active,source))
}
fn render(d:Decision)->String {
    match d {
        Decision::Hold(r)=>format!("hold\t{}",match r{Reason::Conflict=>"conflict",Reason::MissingScope=>"missing_scope",Reason::MissingSource=>"missing_source"}),
        Decision::Act{scope,metric,source_rev}=>format!("act\t{}\t{}\t{}",match scope{Scope::North=>"north",Scope::South=>"south"},match metric{Metric::Units=>"units",Metric::Amount=>"amount",Metric::Count=>"count"},source_rev),
    }
}
fn main(){
    for line in io::stdin().lock().lines(){
        match line.ok().and_then(|s|parse(&s).ok()){
            Some(d)=>println!("{}",render(d)),
            None=>{eprintln!("invalid current spec envelope");std::process::exit(2)}
        }
    }
}
