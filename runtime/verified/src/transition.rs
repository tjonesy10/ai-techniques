//! Pure development transition kernel. All evidence labels are mock fixture inputs,
//! not authenticated claims. No I/O, provider dispatch or authorization capability.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Binding { pub scope:u64, pub revision:u64, pub payload:u64 }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Disposition { Act, Ask, Wait, Abstain, Reject }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase { Ready, Observed, Proposed, Verified, Approved, UnknownEffect, ReceiptChecked, Waiting, Completed, Denied, Failed, Cancelled }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Event {
    Observe { complete:bool, conflict:bool },
    Propose { supported:bool },
    Decide(Disposition),
    Verify { independent_pass:bool },
    Approve { fixture_grant:bool },
    BeginAttempt { current_fixture_grant:bool, current_revision:u64 },
    Receipt { fixture_checked:bool },
    Complete { independent_pass:bool },
    Cancel,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Rejection { Binding, Terminal, Order, MissingPremise, Verification, Grant, Stale, Budget, Uncertain }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct State {
    binding:Binding, phase:Phase, observation_complete:bool, conflict:bool,
    supported:bool, decided:bool, used:u64, limit:u64,
}
impl State {
    pub fn new(binding:Binding, limit:u64)->Self {
        Self{binding,phase:Phase::Ready,observation_complete:false,conflict:false,supported:false,decided:false,used:0,limit}
    }
    pub fn phase(&self)->Phase {self.phase}
    pub fn used(&self)->u64 {self.used}
    pub fn transition(&self, binding:Binding, event:Event)->Result<Self,Rejection> {
        use Event::*;
        use Phase::*;
        use Rejection as R;
        if binding!=self.binding{return Err(R::Binding)}
        if matches!(self.phase,Completed|Denied|Failed|Cancelled){return Err(R::Terminal)}
        if self.used>=self.limit{return Err(R::Budget)}
        let mut next=*self;
        match (self.phase,event) {
            (Ready,Observe{complete,conflict})=>{next.observation_complete=complete;next.conflict=conflict;next.phase=Observed;},
            (Observed,Propose{supported})=>{next.supported=supported;next.phase=Proposed;},
            (Proposed,Decide(d)) if !self.decided => {
                match d {
                    Disposition::Act => {
                        if !self.observation_complete || self.conflict || !self.supported{return Err(R::MissingPremise)}
                        next.decided=true;
                    }
                    Disposition::Ask|Disposition::Wait|Disposition::Abstain=>next.phase=Waiting,
                    Disposition::Reject=>next.phase=Denied,
                }
            }
            (Proposed,Verify{independent_pass}) if self.decided=>{
                next.phase=if independent_pass{Verified}else{Failed};
            }
            (Verified,Approve{fixture_grant})=>{next.phase=if fixture_grant{Approved}else{Denied};}
            (Approved,BeginAttempt{current_fixture_grant,current_revision})=>{
                if current_revision!=self.binding.revision{return Err(R::Stale)}
                if !current_fixture_grant{return Err(R::Grant)}
                next.phase=UnknownEffect; // before any effect; no actual dispatch
            }
            (UnknownEffect,Receipt{fixture_checked})=>{
                if !fixture_checked{return Err(R::Verification)}
                next.phase=ReceiptChecked;
            }
            (ReceiptChecked,Complete{independent_pass})=>{
                if !independent_pass{return Err(R::Verification)}
                next.phase=Completed;
            }
            (UnknownEffect|ReceiptChecked,Cancel)=>return Err(R::Uncertain),
            (_,Cancel)=>next.phase=Cancelled,
            _=>return Err(R::Order),
        }
        next.used=self.used.checked_add(1).ok_or(R::Budget)?;
        Ok(next)
    }
}
