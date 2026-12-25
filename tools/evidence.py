"""Evidence grades derived from ledger fields. Not an independent scientific review."""
from __future__ import annotations

HELD_OUT_MARKERS = (
    "heldout",
    "held-out",
    "held_out",
    "externally_authored",
    "external_public",
    "external_heldout",
    "external_fixed",
    "fixed_public",
)


def _text(value: object) -> str:
    return "" if value is None else str(value).lower()


def is_heldout(experiment: dict, run: dict | None) -> bool:
    status = _text(experiment.get("status"))
    split = _text((run or {}).get("split"))
    blob = status + " " + split
    return any(marker in blob for marker in HELD_OUT_MARKERS)


def has_independent_verification(run: dict | None) -> bool:
    if not run:
        return False
    blob = _text(run.get("verification"))
    if not blob:
        return False
    negatives = (
        "not independently",
        "same contributor",
        "not independently reviewed",
    )
    if any(marker in blob for marker in negatives) and "independen" not in blob.replace("not independently", ""):
        return False
    return any(
        marker in blob
        for marker in (
            "independen",
            "recount",
            "rescore",
            "audit",
            "verifier",
            "oracle",
        )
    )


def has_uncertainty_interval(run: dict | None) -> bool:
    if not run:
        return False
    seeds = run.get("seeds") or []
    if isinstance(seeds, list) and len(seeds) >= 3:
        return True
    blob = _text(run.get("uncertainty"))
    return any(marker in blob for marker in ("confidence interval", "bootstrap", "95%", "ci "))


def grade_finding(experiment: dict, run: dict | None, replication: dict | None = None) -> str:
    """Return A/B/C/D/F.

    A = replicated on held-out with confidence intervals or >=3 seeds
    B = held-out, independently recounted, single split
    C = development with independent verification
    D = single development run or weakly verified
    F = failed replication or aborted without a completed result
    """
    if replication and replication.get("verdict") == "failed":
        return "F"
    if not run or run.get("status") == "aborted":
        return "D" if experiment.get("status") != "planned" else "—"
    heldout = is_heldout(experiment, run)
    verified = has_independent_verification(run)
    interval = has_uncertainty_interval(run)
    replicated = bool(replication and replication.get("verdict") == "replicated")
    partial = bool(replication and replication.get("verdict") == "partially")
    if heldout and verified and (interval or replicated) and not partial:
        return "A"
    if heldout and verified:
        return "B"
    if verified:
        return "C"
    return "D"


def grade_label(grade: str) -> str:
    return {
        "A": "A replicated held-out with intervals or multi-seed",
        "B": "B held-out, independently recounted, single split",
        "C": "C development with independent verification",
        "D": "D single development run or weak verification",
        "F": "F failed replication",
        "—": "ungraded planned work",
    }.get(grade, grade)
