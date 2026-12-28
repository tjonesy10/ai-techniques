//! Pure, typed memory eligibility. No source text, keys, or model outputs are
//! trusted here. The adapter must authenticate signatures, validate immutable
//! nodes and hold current authority through the durable commit.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Kind { External, Agent, OwnerFact, Proposal, Summary, Credential }
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct Taint { pub external: bool, pub agent: bool, pub derived: bool }
impl Taint {
    pub fn union(self, other: Self) -> Self {
        Self { external: self.external || other.external,
               agent: self.agent || other.agent,
               derived: self.derived || other.derived }
    }
}
pub fn admission(kind: Kind, parents: &[Taint]) -> Option<Taint> {
    if kind == Kind::Credential || (kind == Kind::Summary) == parents.is_empty() {
        return None;
    }
    let mut t = match kind {
        Kind::External | Kind::Proposal => Taint { external:true, ..Taint::default() },
        Kind::Agent => Taint { agent:true, ..Taint::default() },
        _ => Taint::default(),
    };
    for p in parents { t = t.union(*p); }
    if kind == Kind::Summary { t.derived |= t.external || t.agent; }
    Some(t)
}
pub fn factual(kind: Kind, taint: Taint) -> bool {
    kind == Kind::OwnerFact && taint == Taint::default()
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Binding { pub scope:u64, pub epoch:u64, pub node:[u8;32],
                     pub digest:[u8;32], pub payload:[u8;32] }
pub fn eligible(kind:Kind, current:Binding, grant:Binding, authenticated:bool,
                read_current:bool, semantic_current:bool) -> bool {
    kind == Kind::Proposal
        && current.epoch != 0
        && authenticated
        && current.scope == grant.scope
        && current.epoch == grant.epoch
        && current.node == grant.node
        && current.digest == grant.digest
        && current.payload == grant.payload
        && read_current
        && semantic_current
}
