//! Restricted synthetic trace runner. Not an effect gateway.
#[path="../transition.rs"]
mod transition;
use transition::*;
use std::io::{self,Read};
fn parse_event(s:&str)->Option<Event>{
    use Event::*;
    Some(match s {
        "observe"=>Observe{complete:true,conflict:false},
        "missing"=>Observe{complete:false,conflict:false},
        "conflict"=>Observe{complete:true,conflict:true},
        "propose"=>Propose{supported:true},"unsupported"=>Propose{supported:false},
        "act"=>Decide(Disposition::Act),"ask"=>Decide(Disposition::Ask),
        "wait"=>Decide(Disposition::Wait),"abstain"=>Decide(Disposition::Abstain),"reject"=>Decide(Disposition::Reject),
        "verify"=>Verify{independent_pass:true},"badverify"=>Verify{independent_pass:false},
        "approve"=>Approve{fixture_grant:true},"deny"=>Approve{fixture_grant:false},
        "begin"=>BeginAttempt{current_fixture_grant:true,current_revision:1},
        "revoked"=>BeginAttempt{current_fixture_grant:false,current_revision:1},
        "stale"=>BeginAttempt{current_fixture_grant:true,current_revision:2},
        "receipt"=>Receipt{fixture_checked:true},"badreceipt"=>Receipt{fixture_checked:false},
        "complete"=>Complete{independent_pass:true},"badcomplete"=>Complete{independent_pass:false},
        "cancel"=>Cancel,_=>return None,
    })
}
fn main(){
    let mut data=String::new();
    if io::stdin().take(1_048_577).read_to_string(&mut data).is_err()||data.len()>1_048_576{std::process::exit(2)}
    let root=Binding{scope:1,revision:1,payload:1};
    for line in data.lines(){
        let mut words=line.split_ascii_whitespace();
        let (Some(id),Some(limit))=(words.next(),words.next())else{std::process::exit(2)};
        let Ok(limit)=limit.parse::<u64>()else{std::process::exit(2)};
        let mut state=State::new(root,limit);
        print!("{id}");
        for word in words {
            let (tag,kind)=word.split_once(':').unwrap_or(("valid",word));
            let binding=match tag {
                "valid"=>root,"scope"=>Binding{scope:2,..root},"rev"=>Binding{revision:2,..root},
                "payload"=>Binding{payload:2,..root},_=>std::process::exit(2),
            };
            let Some(event)=parse_event(kind)else{std::process::exit(2)};
            let verdict=match state.transition(binding,event){
                Ok(next)=>{state=next;"ok".to_string()},
                Err(err)=>format!("{err:?}"),
            };
            print!("\t{verdict}:{:?}:{}",state.phase(),state.used());
        }
        println!();
    }
}
