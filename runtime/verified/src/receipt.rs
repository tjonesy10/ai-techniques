//! Pure receipt-release eligibility. Authentication, current snapshot, and
//! durable prior observation are supplied only by a trusted adapter.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Binding { pub provider:u64, pub scope:u64, pub key:u64, pub payload:[u8;32] }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Receipt { pub binding:Binding, pub effect:u64 }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ReadGrant { pub scope:u64, pub key:u64, pub actor:u64, pub revision:u64, pub allowed:bool }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Decision { HoldRead, InvalidEvidence, Conflict, First, Replay }
pub fn release(expected:Binding, actor:u64, revision:u64, grant:ReadGrant,
               observed:Receipt, authenticated:bool, prior:Option<Receipt>) -> Decision {
    if !grant.allowed || revision == 0 || grant.revision != revision ||
        grant.actor != actor || grant.scope != expected.scope || grant.key != expected.key {
        return Decision::HoldRead;
    }
    if !authenticated || observed.binding != expected || observed.effect == 0 {
        return Decision::InvalidEvidence;
    }
    match prior {
        None => Decision::First,
        Some(p) if p == observed => Decision::Replay,
        Some(_) => Decision::Conflict,
    }
}
