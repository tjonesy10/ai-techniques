"""Exact current/prior answer policies with a retained immutable input log."""
import json
import sqlite3
from src.memory import answer

def summarize(rows, prior=False):
    times = sorted({e["effective_at"] for e in rows}, reverse=True)
    index = int(prior)
    if len(times) <= index:
        return answer("unknown")
    group = [e for e in rows if e["effective_at"] == times[index]]
    evidence = sorted(e["id"] for e in group)
    values = {(type(e["value"]), e["value"]) for e in group}
    return answer("conflict", evidence=evidence) if len(values) != 1 else answer("known", group[0]["value"], evidence)

def policy(events, query, retract):
    key = query["key"]
    if key not in query["allowed_keys"]:
        return answer("denied")
    seen = [e for e in events if e["key"] == key and e["observed_at"] <= query["known_through"]]
    if any(e["op"] == "withhold" for e in seen):
        return answer("withheld")
    eligible = [e for e in seen if e["effective_at"] <= query["as_of"]]
    invalid = {e["target"] for e in eligible if e["op"] == "retract"} if retract else set()
    rows = [e for e in eligible if e["op"] == "set" and e["id"] not in invalid]
    return summarize(rows, query["kind"] == "prior")

def chronological(events, query):
    return policy(events, query, False)

def coarse(events, query):
    return policy(events, query, True)

def sql_reference(events, query):
    if query["key"] not in query["allowed_keys"]:
        return answer("denied")
    # SQL qualifies sources and materializes the live timestamp group separately from Python.
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE events(id TEXT PRIMARY KEY, key TEXT, op TEXT, effective INT, observed INT, payload TEXT, target TEXT)")
        db.executemany("INSERT INTO events VALUES (?,?,?,?,?,?,?)",
                       [(e["id"], e["key"], e["op"], e["effective_at"], e["observed_at"],
                         json.dumps(e.get("value"), sort_keys=True), e.get("target")) for e in events])
        if db.execute("SELECT 1 FROM events WHERE key=? AND observed<=? AND op='withhold' LIMIT 1",
                      (query["key"], query["known_through"])).fetchone():
            return answer("withheld")
        rows = db.execute("""
            WITH eligible AS (
                SELECT * FROM events WHERE key=? AND observed<=? AND effective<=?
            ), live AS (
                SELECT s.* FROM eligible s WHERE s.op='set' AND NOT EXISTS
                    (SELECT 1 FROM eligible r WHERE r.op='retract' AND r.target=s.id)
            ), chosen AS (
                SELECT DISTINCT effective FROM live ORDER BY effective DESC LIMIT 1 OFFSET ?
            )
            SELECT id,payload FROM live JOIN chosen USING(effective) ORDER BY id
        """, (query["key"], query["known_through"], query["as_of"], int(query["kind"]=="prior"))).fetchall()
        if not rows:
            return answer("unknown")
        values = [json.loads(payload) for _,payload in rows]
        evidence = [id for id,_ in rows]
        if any(type(v) is not type(values[0]) or v != values[0] for v in values):
            return answer("conflict", evidence=evidence)
        return answer("known", values[0], evidence)
    finally:
        db.close()
