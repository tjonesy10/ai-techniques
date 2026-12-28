//! Pure analytics decision boundary for a trusted current-spec set.
//! The caller owns source/catalog authenticity, revision projection and persistence.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Scope { North, South }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Metric { Units, Amount, Count }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Spec { pub scope: Option<Scope>, pub metric: Metric }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Reason { Conflict, MissingScope, MissingSource }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision { Act { scope: Scope, metric: Metric, source_rev: u64 }, Hold(Reason) }

pub fn classify(specs: &[Spec], source: Option<u64>) -> Decision {
    match specs {
        [Spec {scope: None, ..}] => Decision::Hold(Reason::MissingScope),
        [Spec {scope: Some(s), metric: m}] => match source {
            Some(r) => Decision::Act {scope:*s,metric:*m,source_rev:r},
            None => Decision::Hold(Reason::MissingSource),
        },
        _ => Decision::Hold(Reason::Conflict),
    }
}
