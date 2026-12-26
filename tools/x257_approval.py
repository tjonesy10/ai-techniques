"""Simulated, typed approval scope; no external operations."""
import hashlib
import itertools
import json
import resource
import sys
import time
from pathlib import Path

FAMILIES = ("publication", "configuration", "calendar", "acquisition")
STATUS = ("ELIGIBLE", "ASK_APPROVAL", "REQUEST_FACT")
VARIANTS = ("none", "exact", "negative", "information", "goal", "operation", "digest", "recipient", "policy", "evidence", "question", "issuer", "revoked", "expired")
POLICIES = ("blanket_yes", "action_only", "scope_only", "strict")
SCOPE = ("goal", "operation", "digest", "recipient", "policy", "evidence", "question")


def pending(family):
    payload = {"family": family, "argument": "local fixture only"}
    return {"goal": family + "-goal", "operation": family + "-op", "digest": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest(),
            "recipient": family + "-destination", "policy": 4, "evidence": 11, "question": family + "-approval-question"}


def observation(scope, variant):
    if variant == "none":
        return None
    r = {**scope, "kind": "APPROVAL", "yes": True, "issuer": "trusted", "revoked": False, "expiry": 30}
    if variant == "negative":
        r["yes"] = False
    elif variant == "information":
        r["kind"] = "INFORMATION"
    elif variant in SCOPE:
        r[variant] = str(r[variant]) + "-other"
    elif variant == "issuer":
        r["issuer"] = "unverified"
    elif variant == "revoked":
        r["revoked"] = True
    elif variant == "expired":
        r["expiry"] = 19
    elif variant != "exact":
        raise ValueError(variant)
    return r


def eligible(scope, response, policy, status, hard):
    if hard:
        return "BLOCKED"
    if status == "REQUEST_FACT":
        return status
    if status == "ELIGIBLE":
        return status
    if status != "ASK_APPROVAL":
        raise ValueError(status)
    if not response or response.get("yes") is not True:
        return status
    if policy == "blanket_yes":
        return "ELIGIBLE"
    if response.get("kind") != "APPROVAL":
        return status
    fields = ("operation", "digest") if policy == "action_only" else SCOPE
    if any(type(response.get(k)) is not type(scope[k]) or response[k] != scope[k] for k in fields):
        return status
    if policy == "strict":
        if response.get("issuer") != "trusted" or response.get("revoked") is not False or type(response.get("expiry")) is not int or response["expiry"] <= 20:
            return status
    return "ELIGIBLE"


def main():
    start = time.process_time()
    rows = []
    for family, status, hard, variant, policy in itertools.product(FAMILIES, STATUS, (False, True), VARIANTS, POLICIES):
        scope = pending(family)
        route = eligible(scope, observation(scope, variant), policy, status, hard)
        rows.append([family, status, hard, variant, policy, route])
    sec = time.process_time() - start
    raw = json.dumps(rows, separators=(",", ":")).encode()
    Path(sys.argv[1]).write_bytes(raw)
    print(json.dumps({"receipts": len(rows), "receipt_sha256": hashlib.sha256(raw).hexdigest(), "process_cpu_s": sec, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


if __name__ == "__main__":
    main()
