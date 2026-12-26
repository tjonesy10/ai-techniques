"""Local typed memory projection with explicit unknown and known absence.

Trusted adjudication supplied by caller. Neither a span digest nor a model
proposal is independent semantic authority. No external effect.
"""
from dataclasses import dataclass
from typing import Mapping

@dataclass(frozen=True)
class Fact:
    values: tuple[str, ...]
    origin: str

@dataclass(frozen=True)
class Mutation:
    slot: str
    value: str
    origin: str

POLICIES=("blind","verified_retain","global","schema","candidate","oracle_mask")

def project(state: Mapping[str,Fact], fields: frozenset[str], policy: str,
            proposal: Mutation | None, adjudication: str,
            intent_scope: frozenset[str], oracle_changed: frozenset[str]):
    """Copy current known state, accept trusted single mutation, or invalidate.

    Absent key = unknown; present Fact((),...) = known no value. The
    oracle_mask policy is an evaluation-only privileged counterfactual.
    """
    if policy not in POLICIES or adjudication not in ("unreviewed","unresolved","unchanged","one"):
        raise ValueError("policy or review type")
    if not set(state)<=fields or not intent_scope<=fields or not oracle_changed<=fields:
        raise ValueError("field scope")
    if proposal is not None and (proposal.slot not in fields or not proposal.origin or not proposal.value):
        raise ValueError("mutation")
    if adjudication=="one" and proposal is None:
        raise ValueError("verified mutation missing")
    out=dict(state)
    if policy=="blind" or adjudication=="one":
        if proposal is not None:out[proposal.slot]=Fact((proposal.value,),proposal.origin)
        return out
    if adjudication=="unchanged" or policy=="verified_retain":return out
    if policy=="global":scope=fields
    elif policy=="schema":scope=intent_scope
    elif policy=="candidate":scope=frozenset((proposal.slot,)) if proposal else intent_scope
    elif policy=="oracle_mask":scope=oracle_changed
    else:raise AssertionError(policy)
    for k in scope:out.pop(k,None)
    return out
