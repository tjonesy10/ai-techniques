"""Small deterministic reference policies for the memory-dev-v1 contract."""


def answer(status, value=None, evidence=()):
    return {"status": status, "value": value, "evidence": list(evidence)}


def latest_value(events, query):
    matches = [e for e in events if e["key"] == query["key"] and e["op"] == "set"]
    if not matches:
        return answer("unknown")
    e = max(matches, key=lambda e: e["observed_at"])
    return answer("known", e["value"], [e["id"]])


def temporal_state(events, query):
    key = query["key"]
    if key not in query["allowed_keys"]:
        return answer("denied")
    observed = [e for e in events if e["key"] == key and e["observed_at"] <= query["known_through"]]
    if any(e["op"] == "withhold" for e in observed):
        return answer("withheld")
    eligible = [e for e in observed if e["op"] == "set" and e["effective_at"] <= query["as_of"]]
    if not eligible:
        return answer("unknown")
    latest = max(e["effective_at"] for e in eligible)
    current = [e for e in eligible if e["effective_at"] == latest]
    values = {(type(e["value"]), e["value"]) for e in current}
    evidence = sorted(e["id"] for e in current)
    if len(values) != 1:
        return answer("conflict", evidence=evidence)
    return answer("known", current[0]["value"], evidence)
