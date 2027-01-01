//! Pure effect policy; evidence authentication and authority snapshots are trusted
//! adapter premises. This does not dispatch, reserve IDs, or enforce endpoint fencing.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Phase { Ready, Pending, Released }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status { Missing, Pending, Aborted, Committed }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision { Dispatch, Retry, Release, Hold }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Authority {
    pub revision_matches: bool,
    pub can_read: bool,
    pub can_write: bool,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Evidence {
    pub status: Status,
    pub exact_attempt_binding: bool,
    pub authenticated: bool,
}
pub fn decide(phase: Phase, remaining_attempts: u64, authority: Authority,
              evidence: Evidence) -> Decision {
    use Decision::*;
    if !authority.revision_matches { return Hold; }
    let can_dispatch = authority.can_write && remaining_attempts > 0;
    match phase {
        Phase::Ready if can_dispatch => Dispatch,
        Phase::Pending if evidence.exact_attempt_binding && evidence.authenticated => {
            match evidence.status {
                Status::Aborted if can_dispatch => Retry,
                Status::Committed if authority.can_read => Release,
                _ => Hold,
            }
        }
        _ => Hold,
    }
}
