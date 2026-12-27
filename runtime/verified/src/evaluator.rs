//! Two admitted fixture shapes only. No connector, provider, or authority.
use super::{Validated, Op, Effect, transition::*};

#[derive(Clone, Debug)]
pub struct Request<'a> {
    pub tenant: &'a str, pub scope: &'a str, pub task: &'a str, pub revision: u64,
    pub model: &'a str, pub config: &'a str, pub artifact: &'a str,
    pub observation: &'a str, pub proposal: &'a str, pub verification: bool,
    pub approval: bool, pub current_grant: bool, pub current_revision: u64,
    pub receipt: bool, pub acceptance: bool,
}
#[derive(Clone, Copy)]
struct Proposal { supported: bool, recommended: Disposition }
/// The only adapter is deterministic and has no tool access. Fixture labels
/// simulate model output; no inference or token usage is measured.
fn fake(r: &Request<'_>) -> Option<Proposal> {
    use Disposition::*;
    let (supported,recommended)=match r.proposal {
        "act"=>(true,Act), "unsupported"=>(false,Act), "ask"=>(true,Ask),
        "wait"=>(true,Wait), "abstain"=>(false,Abstain), "reject"=>(true,Reject),
        _=>return None,
    };
    Some(Proposal{supported,recommended})
}
#[derive(Debug)]
pub struct Trace {
    pub result: &'static str, pub phase: Phase, pub steps: u64, pub calls: u64,
    pub units: u64, pub nodes: Vec<String>, pub disposition: Option<Disposition>,
}
impl Trace {
    fn new()->Self {Self{result:"done",phase:Phase::Ready,steps:0,calls:0,units:0,nodes:vec![],disposition:None}}
}
pub fn evaluate(g:&Validated,r:&Request<'_>)->Trace {
    use Op::*;
    let mut t=Trace::new();
    if g.identity()!=(r.tenant,r.scope,r.task,r.revision) {
        t.result="identity";return t
    }
    if (r.model,r.config,r.artifact)!=("fake-v1","deterministic-v1","fixture-v1") {
        t.result="adapter";return t
    }
    let ops:Vec<_>=g.order.iter().map(|id|g.draft.nodes[id].op).collect();
    let full=[Observe,Retrieve,Propose,Decide,Verify,RequestApproval,Execute,Reconcile,Commit,Terminate];
    let hold=[Observe,Retrieve,Propose,Decide,Wait,Terminate];
    // Because every operation is unique in these signatures and port types were
    // validated, the required predecessor edges are unique. No generic DAG execution.
    if ops!=full && ops!=hold {t.result="shape";return t}
    let (complete,conflict)=match r.observation {
        "complete"=>(true,false),"missing"=>(false,false),"conflict"=>(true,true),
        _=>{t.result="input";return t}
    };
    // The numeric transition binding is local to this single run, never used
    // across tasks; exact string tuple checked above. No persisted identity.
    let b=Binding{scope:1,revision:r.revision,payload:1};
    let (max_steps,max_calls,max_cost)=g.budget();
    let mut state=State::new(b,max_steps);
    let mut proposal=None;
    for id in &g.order {
        let op=g.draft.nodes[id].op;
        if (state.phase()==Phase::Waiting && op!=Wait && op!=Terminate)
            || matches!(state.phase(),Phase::Denied|Phase::Failed) {
            t.result="hold";break
        }
        let charge=u64::from(op.effect()!=Effect::None || op==Propose);
        if t.steps>=max_steps || t.calls.checked_add(charge).is_none_or(|x|x>max_calls) || t.units>=max_cost {
            t.result="budget";break
        }
        t.steps+=1;t.calls+=charge;t.units+=1;t.nodes.push(id.0.clone());
        let event=match op {
            Observe=>Some(Event::Observe{complete,conflict}),
            Retrieve=>None,
            Propose=>{
                proposal=fake(r);
                let Some(p)=proposal else {t.result="model_error";break};
                Some(Event::Propose{supported:p.supported})
            }
            Decide=>{
                let p=proposal.expect("admitted dependencies");
                // Independent policy overrides an unsupported proposed Act.
                let d=if p.recommended==Disposition::Act {
                    if conflict {Disposition::Abstain}
                    else if !complete {Disposition::Ask}
                    else if !p.supported {Disposition::Abstain}
                    else if ops==hold {Disposition::Wait}
                    else {Disposition::Act}
                } else {p.recommended};
                t.disposition=Some(d);Some(Event::Decide(d))
            }
            Verify=>Some(Event::Verify{independent_pass:r.verification}),
            RequestApproval=>Some(Event::Approve{fixture_grant:r.approval}),
            Execute=>Some(Event::BeginAttempt{current_fixture_grant:r.current_grant,current_revision:r.current_revision}),
            Reconcile=>Some(Event::Receipt{fixture_checked:r.receipt}),
            Commit=>Some(Event::Complete{independent_pass:r.acceptance}),
            Wait|Terminate=>None,
        };
        if let Some(e)=event {
            match state.transition(b,e) {
                Ok(next)=>state=next,
                Err(err)=>{
                    t.result=match err {
                        Rejection::Grant=>"grant",Rejection::Stale=>"stale",
                        Rejection::Verification=>"verification",Rejection::Budget=>"budget",
                        _=>"transition",
                    };break
                }
            }
        }
        t.phase=state.phase();
    }
    t
}
