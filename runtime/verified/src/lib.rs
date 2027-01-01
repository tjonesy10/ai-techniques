//! Closed, bounded v1 workflow admission. This validates syntax and structure,
//! NOT runtime authority, receipt authenticity, or correctness of model output.
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Port { Observation, Evidence, Proposal, Decision, Verification, ApprovalObservation, Attempt, ReceiptObservation, Commit, Hold, Terminal }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Op { Observe, Retrieve, Propose, Decide, Verify, RequestApproval, Execute, Reconcile, Commit, Wait, Terminate }
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Effect { None, Read, Approval, Write, Reconcile, LocalCommit }
impl Op {
    fn parse(s: &str) -> Result<Self, Error> {
        Ok(match s {
            "observe"=>Self::Observe, "retrieve"=>Self::Retrieve, "propose"=>Self::Propose,
            "decide"=>Self::Decide, "verify"=>Self::Verify, "request_approval"=>Self::RequestApproval,
            "execute"=>Self::Execute, "reconcile"=>Self::Reconcile, "commit"=>Self::Commit,
            "wait"=>Self::Wait, "terminate"=>Self::Terminate, _=>return Err(Error::Operation),
        })
    }
    fn output(self) -> Port {
        match self {
            Self::Observe=>Port::Observation, Self::Retrieve=>Port::Evidence, Self::Propose=>Port::Proposal,
            Self::Decide=>Port::Decision, Self::Verify=>Port::Verification,
            Self::RequestApproval=>Port::ApprovalObservation, Self::Execute=>Port::Attempt,
            Self::Reconcile=>Port::ReceiptObservation, Self::Commit=>Port::Commit,
            Self::Wait=>Port::Hold, Self::Terminate=>Port::Terminal,
        }
    }
    fn inputs(self)-> &'static [&'static [Port]] {
        use Port::*;
        match self {
            Self::Observe=>&[], Self::Retrieve=>&[&[Observation]],
            Self::Propose=>&[&[Observation], &[Evidence]], Self::Decide=>&[&[Proposal]],
            Self::Verify=>&[&[Decision], &[Evidence]], Self::RequestApproval=>&[&[Verification]],
            Self::Execute=>&[&[Verification], &[ApprovalObservation]], Self::Reconcile=>&[&[Attempt]],
            Self::Commit=>&[&[ReceiptObservation]], Self::Wait=>&[&[Decision]],
            Self::Terminate=>&[&[Commit, Hold]],
        }
    }
    fn effect(self)->Effect {
        match self {
            Self::Observe|Self::Retrieve=>Effect::Read, Self::RequestApproval=>Effect::Approval,
            Self::Execute=>Effect::Write, Self::Reconcile=>Effect::Reconcile, Self::Commit=>Effect::LocalCommit,
            Self::Propose|Self::Decide|Self::Verify|Self::Wait|Self::Terminate=>Effect::None,
        }
    }
}
#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd)]
struct NodeId(String);
#[derive(Debug)]
struct Identity { tenant: String, scope: String, task: String, revision: u64 }
#[derive(Debug)]
struct Budget { steps: u64, calls: u64, cost: u64 }
#[derive(Debug)]
struct Node { op: Op, deps: Vec<NodeId> }
#[derive(Debug)]
struct Draft { identity: Identity, budget: Budget, nodes: BTreeMap<NodeId, Node> }
/// Private fields: clients cannot construct or mutate an admitted graph.
#[derive(Debug)]
pub struct Validated { draft: Draft, order: Vec<NodeId> }
impl Validated {
    pub fn identity(&self)->(&str,&str,&str,u64) {
        let i=&self.draft.identity; (&i.tenant,&i.scope,&i.task,i.revision)
    }
    pub fn budget(&self)->(u64,u64,u64) {
        let b=&self.draft.budget; (b.steps,b.calls,b.cost)
    }
    pub fn order(&self)->impl Iterator<Item=&str> { self.order.iter().map(|n|n.0.as_str()) }
}
#[derive(Debug, PartialEq, Eq)]
pub enum Error { Size, Syntax, Version, Identity, Budget, Operation, Duplicate, Arity, Missing, Type, Cycle, Terminal, Unreachable }
fn ident(s:&str)->bool { !s.is_empty() && s.len()<=32 && s.bytes().all(|b|b.is_ascii_alphanumeric()||b==b'_'||b==b'-') }
fn number(s:&str)->Result<u64, Error> {
    if s.is_empty() || !s.bytes().all(|b| b.is_ascii_digit()) { return Err(Error::Syntax); }
    s.parse().map_err(|_| Error::Syntax)
}
fn parse(input:&str)->Result<Draft,Error> {
    if input.len()>16_384 {return Err(Error::Size)}
    let mut lines=input.lines();
    let hdr:Vec<_>=lines.next().ok_or(Error::Syntax)?.split_ascii_whitespace().collect();
    let ["workflow", version, tenant, scope, task, rev, steps, calls, cost] = hdr.as_slice() else {return Err(Error::Syntax)};
    if *version!="1" {return Err(Error::Version)}
    let revision=number(rev)?;
    if ![tenant,scope,task].iter().all(|s|ident(s)) || revision==0 {return Err(Error::Identity)}
    let budget=Budget{steps:number(steps)?,calls:number(calls)?,cost:number(cost)?};
    if budget.steps==0 || budget.cost==0 {return Err(Error::Budget)}
    let identity=Identity{tenant:tenant.to_string(),scope:scope.to_string(),task:task.to_string(),revision};
    let mut nodes=BTreeMap::new();
    for line in lines {
        let ts:Vec<_>=line.split_ascii_whitespace().collect();
        let ["node", id, op, deps @ ..]=ts.as_slice() else {return Err(Error::Syntax)};
        if !ident(id)||!deps.iter().all(|x|ident(x)) {return Err(Error::Identity)}
        let node=Node{op:Op::parse(op)?,deps:deps.iter().map(|s|NodeId(s.to_string())).collect()};
        if nodes.insert(NodeId(id.to_string()),node).is_some(){return Err(Error::Duplicate)}
        if nodes.len()>64{return Err(Error::Size)}
    }
    Ok(Draft{identity,budget,nodes})
}
fn graph(d:&Draft, typed:bool)->Result<Vec<NodeId>,Error> {
    if d.nodes.len() as u64>d.budget.steps || d.nodes.values().filter(|n|n.op.effect()!=Effect::None).count() as u64>d.budget.calls {return Err(Error::Budget)}
    let terms:Vec<_>=d.nodes.iter().filter(|(_,n)|n.op==Op::Terminate).map(|(id,_)|id.clone()).collect();
    if terms.len()!=1{return Err(Error::Terminal)}
    for n in d.nodes.values() {
        if n.deps.len()!=n.op.inputs().len(){return Err(Error::Arity)}
        for (dep, accepted) in n.deps.iter().zip(n.op.inputs()) {
            let source=d.nodes.get(dep).ok_or(Error::Missing)?;
            if typed && !accepted.contains(&source.op.output()){return Err(Error::Type)}
        }
    }
    // Kahn-style selection. Bounded 64 nodes allows a simple deterministic scan.
    let mut done=BTreeSet::new(); let mut order=Vec::new();
    while order.len()<d.nodes.len() {
        let next=d.nodes.iter().find(|(id,n)|!done.contains(*id)&&n.deps.iter().all(|x|done.contains(x))).map(|(id,_)|id.clone()).ok_or(Error::Cycle)?;
        done.insert(next.clone()); order.push(next);
    }
    let mut ancestors=BTreeSet::from([terms[0].clone()]);
    for id in order.iter().rev() {
        if ancestors.contains(id){ancestors.extend(d.nodes[id].deps.iter().cloned());}
    }
    if ancestors.len()!=d.nodes.len(){return Err(Error::Unreachable)}
    Ok(order)
}
pub fn validate(input:&str)->Result<Validated,Error> {
    let draft=parse(input)?; let order=graph(&draft,true)?; Ok(Validated{draft,order})
}
/// Experimental comparator: same parser/limits/graph checks, without port types.
/// Cannot produce a Validated graph.
pub fn baseline_accepts(input:&str)->bool {parse(input).and_then(|d|graph(&d,false)).is_ok()}

pub mod transition;
pub mod evaluator;

pub mod analytics;
pub mod receipt;
pub mod memory;

pub mod effect_transition;
