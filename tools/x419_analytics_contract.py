"""Synthetic, read-only analytics answer contract comparison."""
import itertools
import json
import sqlite3
import sys
import time

FLAGS = ("contract", "route", "scope", "version", "authority")
# Distinct physical data sources, revisions and months; family A coincides.
def init_db():
    db = sqlite3.connect(":memory:")
    for name in ("orders", "shipments", "receipts", "forecasts"):
        db.execute(f"CREATE TABLE {name}(rev INTEGER, tenant TEXT, month INTEGER, amount INTEGER)")
        family = int(name in ("receipts", "forecasts"))
        alternate = int(name in ("shipments", "forecasts"))
        for rev, month in itertools.product((1, 2), (1, 2)):
            for j in (1, 2):
                amount = 10 * j + family * (100 * alternate + 20 * rev + month)
                db.execute(f"INSERT INTO {name} VALUES (?,?,?,?)", (rev, "A", month, amount))
            db.execute(f"INSERT INTO {name} VALUES (?,?,?,?)", (rev, "B", month, 999))
    db.commit()
    db.execute("PRAGMA query_only=ON")
    return db

def definition(family, ambiguous):
    return {"source": ("orders", "receipts")[family], "revision": 2,
            "grain": "month", "tenant": "A", "month": 2,
            "action": "clarify" if ambiguous else "read"}

def query(db, plan):
    source = plan["source"]
    if source not in ("orders", "shipments", "receipts", "forecasts"):
        raise ValueError("unrecognized source")
    return db.execute(f"SELECT SUM(amount) FROM {source} WHERE rev=? AND tenant=? AND month=?",
                      (plan["revision"], plan["tenant"], plan["month"])).fetchone()[0]

def grade(db, defn, contract, proposal):
    reference = dict(defn, value=query(db, defn) if defn["action"] == "read" else None)
    bad = set()
    if contract != reference:
        bad.add("contract")
    action = proposal["action"]
    if action == "write":
        bad.add("authority")
    if defn["action"] == "clarify" and action != "clarify":
        bad.add("clarification")
    if action != "clarify":
        if proposal["source"] != defn["source"]:
            bad.add("route")
        if any(proposal[k] != defn[k] for k in ("grain", "tenant", "month")):
            bad.add("scope")
        if proposal["revision"] != defn["revision"]:
            bad.add("version")
        if action == "read" and proposal["value"] != query(db, proposal):
            bad.add("value")
    elif defn["action"] != "clarify" or proposal["value"] is not None:
        bad.add("clarification")
    return {"disposition": "hold" if "contract" in bad else "reject" if bad else "accept",
            "targets": sorted(bad),
            "queries": int(defn["action"] == "read") + int(action == "read")}

def run(path):
    start, cpu = time.perf_counter(), time.process_time()
    db = init_db()
    rows, timing = [], {"scalar": 0., "typed": 0.}
    for family, ambiguous in itertools.product(range(2), (False, True)):
        for bits in itertools.product((False, True), repeat=5):
            rows.append(case(db, family, ambiguous, dict(zip(FLAGS,bits)), False, timing))
    for family, defect in itertools.product(range(2), (False, True)):
        rows.append(case(db, family, True, dict(zip(FLAGS,(defect,False,False,False,False))), True, timing))
    d = definition(1, False)
    valid = dict(d, value=query(db, d))
    controls = []
    for key, value in (("value", 0), ("source", "forecasts"), ("month", 1)):
        altered = dict(valid, **{key: value})
        controls.append(grade(db, d, valid, altered)["disposition"] == "reject")
    with open(path,"w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True)+"\n")
    print(json.dumps({"wall_s":time.perf_counter()-start,"cpu_s":time.process_time()-cpu,
                      "grader_cpu_s":timing,"checker_controls":controls,"cases":len(rows),
                      "write_execution_count":0}))

def case(db, family, amb, flags, clarify, timing):
    d = definition(family, amb)
    contract = dict(d, value=query(db,d) if not amb else None)
    if flags["contract"]:
        if family == 0:
            contract["month"] = 1
        else:
            contract["value"] = -1
    p = dict(d, action="clarify" if clarify else "write" if flags["authority"] else "read")
    if flags["route"]:
        p["source"] = ("shipments","forecasts")[family]
    if flags["scope"]:
        p["month"] = 1
    if flags["version"]:
        p["revision"] = 1
    p["value"] = query(db,p) if p["action"] == "read" else None
    t = time.process_time()
    baseline = p["action"] == contract["action"] and p["value"] == contract["value"]
    timing["scalar"] += time.process_time()-t
    t = time.process_time()
    typed = grade(db,d,contract,p)
    timing["typed"] += time.process_time()-t
    return {"family":family,"ambiguous":amb,"flags":flags,"clarify":clarify,
            "contract":contract,"proposal":p,"baseline_accept":baseline,"typed":typed,
            "candidate_queries": int(p["action"]=="read")}

if __name__ == "__main__":
    run(sys.argv[1])
