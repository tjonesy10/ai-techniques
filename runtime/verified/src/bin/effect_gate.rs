//! Strict typed command line for the pure effect policy. No authority lookup.
use verified_ir::effect_transition::{decide, Authority, Decision, Evidence, Phase, Status};
fn bit(s: &str) -> Result<bool, ()> {
    match s { "0" => Ok(false), "1" => Ok(true), _ => Err(()) }
}
fn run() -> Result<Decision, ()> {
    let xs: Vec<_> = std::env::args().skip(1).collect();
    let [phase, left, rev, read, write, status, bound, auth] = xs.as_slice() else {return Err(())};
    let phase = match phase.as_str() {
        "ready"=>Phase::Ready, "pending"=>Phase::Pending, "released"=>Phase::Released, _=>return Err(())
    };
    let status = match status.as_str() {
        "missing"=>Status::Missing, "pending"=>Status::Pending, "aborted"=>Status::Aborted,
        "committed"=>Status::Committed, _=>return Err(())
    };
    if !matches!(left.as_str(), "0"|"1"|"2"|"3") {return Err(())}
    Ok(decide(phase,left.parse().map_err(|_| ())?,Authority{
        revision_matches:bit(rev)?,can_read:bit(read)?,can_write:bit(write)?
    }, Evidence{status,exact_attempt_binding:bit(bound)?,authenticated:bit(auth)?}))
}
fn main() {
    match run() {
        Ok(d)=>println!("{}",match d {Decision::Dispatch=>"dispatch",Decision::Retry=>"retry",
            Decision::Release=>"release",Decision::Hold=>"hold"}),
        Err(())=>std::process::exit(2),
    }
}
