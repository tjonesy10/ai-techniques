"""Conservative evidence grades. Ledger claims are not independent scientific review."""
from __future__ import annotations
import math
import re

HELD_OUT_SPLITS = frozenset({
    "heldout","externally_authored_fixed_test","external_public_fixed_test",
    "external_public_fixed_test_with_custom_role_partition","fixed_public_dev_new_to_lab",
    "fresh_public_dev_ranges","fresh_public_dev_metamorphic","fresh_public_fixed_slice",
    "external_fixed_transport_not_answer_accuracy","external_fixed_decision_diagnostic",
    "external_fixed_label_balanced_multiple_choice_diagnostic","external_fixed_cross_corpus_transfer",
    "external_heldout","external_fixed_slice",
})
def _text(value):
    return "" if value is None else str(value).lower()

def is_heldout(experiment, run):
    return experiment.get("status")=="heldout_completed" and (run or {}).get("split") in HELD_OUT_SPLITS

def has_independent_verification(run):
    if not run: return False
    # Future records should use a reviewed structured status. Legacy descriptions
    # are provisional, and negated clauses never establish verification.
    if "verification_status" in run:
        return run["verification_status"]=="independent_outcome_check"
    marker = r"(?:independen\w*|recount\w*|rescor\w*|audit\w*|verif(?:ier|y|ied)\w*|oracle)"
    for clause in re.split(r";|\.(?:\s|$)",_text(run.get("verification"))):
        if re.search(r"\b(?:no|not|without|never|unverified)\s+(?:\w+\s+){0,3}"+marker,clause):
            continue
        if re.search(marker+r"[^.;]{0,35}\bnot\s+(?:performed|done|completed|available|verified)\b",clause):
            continue
        if re.search(marker,clause):
            return True
    return False

def has_uncertainty_interval(run):
    """A real structured numeric interval or >=3 distinct integer seeds."""
    if not run: return False
    seeds=run.get("seeds") or []
    if isinstance(seeds,list) and len({s for s in seeds if type(s) is int})>=3:
        return True
    interval=run.get("confidence_interval")
    if isinstance(interval,dict):
        low,high,level=(interval.get(k) for k in ("low","high","level"))
        if all(type(v) in (int,float) and math.isfinite(v) for v in (low,high,level)):
            return low<high and 0<level<1 and bool(interval.get("metric"))
    return False

def _threshold_changed(run):
    if run.get("threshold_deviation") is True: return True
    text=_text(run.get("deviations"))
    return bool("threshold" in text and re.search(r"\b(changed|adjusted|relaxed|post.hoc)\b",text) and not re.search(r"\b(no|none|not)\b",text))

def linked_replication_run(replication, experiments_by_id, runs_by_id):
    if not replication: return None
    exp=experiments_by_id.get(replication.get("experiment_id"),{})
    for rid in reversed(exp.get("run_ids") or []):
        run=runs_by_id.get(rid)
        if run and run.get("experiment_id")==replication.get("experiment_id") and run.get("status")=="completed":
            return run
    return None

def grade_finding(experiment,run,replication=None,replication_run=None):
    if replication and replication.get("verdict")=="failed": return "F"
    if not run or run.get("status")!="completed":
        return "—" if experiment.get("status")=="planned" else "D"
    heldout=is_heldout(experiment,run)
    verified=has_independent_verification(run)
    if not verified: return "D"
    if _threshold_changed(run): return "C"
    replicated=bool(replication and replication.get("verdict")=="replicated" and replication.get("original_run_id",run.get("id"))==run.get("id"))
    # Independent recount of deterministic fixed data remains B, unless an actual
    # uncertainty record or distinct seeds is present in the original or linked audit.
    linked=bool(replication_run and replication and replication_run.get("experiment_id")==replication.get("experiment_id") and replication_run.get("status")=="completed" and replication_run.get("split") in HELD_OUT_SPLITS and has_independent_verification(replication_run) and not _threshold_changed(replication_run))
    uncertainty=has_uncertainty_interval(run) or (linked and has_uncertainty_interval(replication_run))
    if heldout and replicated and uncertainty: return "A"
    return "B" if heldout else "C"

def grade_label(grade: str) -> str:
    return {
        "A": "A replicated held-out with intervals or multi-seed",
        "B": "B held-out, independently recounted, single split",
        "C": "C development with independent verification",
        "D": "D single development run or weak verification",
        "F": "F failed replication",
        "—": "ungraded planned work",
    }.get(grade, grade)
