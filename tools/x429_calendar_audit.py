"""Independent SQL grouping and audit for X429, never imports candidate code."""
import argparse
import copy
import hashlib
import json
import sqlite3
from pathlib import Path


def reference(root, previous):
    db = sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE exp(id TEXT PRIMARY KEY, payload TEXT);
    CREATE TABLE run(id TEXT PRIMARY KEY, xid TEXT, payload TEXT);
    CREATE TABLE pre(id TEXT PRIMARY KEY, xid TEXT, payload TEXT);
    """)
    hashes = {}
    for file, table in [("experiments", "exp"), ("runs", "run"), ("preregistrations", "pre")]:
        raw = (root / "data" / (file + ".jsonl")).read_bytes()
        hashes[file] = hashlib.sha256(raw).hexdigest()
        for line in raw.decode().splitlines():
            v = json.loads(line)
            xid = v.get("experiment_id", v["id"])
            if xid == "X429":
                continue
            if table == "exp":
                db.execute("INSERT INTO exp VALUES (?,?)", (v["id"], line))
            else:
                db.execute(f"INSERT INTO {table} VALUES (?,?,?)", (v["id"], xid, line))
    rows = {}
    for xid, body in db.execute("SELECT id,payload FROM exp ORDER BY id"):
        e = json.loads(body)
        r = [json.loads(x[0]) for x in db.execute("SELECT payload FROM run WHERE xid=? ORDER BY id", (xid,))]
        p = [json.loads(x[0]) for x in db.execute("SELECT payload FROM pre WHERE xid=? ORDER BY id", (xid,))]
        packed = json.dumps({"experiments": [e], "runs": r, "preregistrations": p},
                            sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        a = [x["id"] for x in r]
        d = sorted(e.get("run_ids", []))
        rows[xid] = {
            "status": e["status"], "declared": d, "actual": a,
            "completed": [x["id"] for x in r if x["status"] == "completed"],
            "independent": [x["id"] for x in r if x.get("verification_status") == "independent_outcome_check"],
            "prereg": [[x["id"], x["registration_kind"]] for x in p],
            "dangling": sorted(x for x in set(d) if x not in a),
            "undeclared": sorted(x for x in a if x not in d),
            "digest": hashlib.sha256(packed.encode()).hexdigest(),
        }
    result = {"file_hashes": hashes, "rows": rows}
    for name, table in [("orphan_runs", "run"), ("orphan_prereg", "pre")]:
        result[name] = [x[0] for x in db.execute(f"SELECT id FROM {table} WHERE xid NOT IN (SELECT id FROM exp) ORDER BY id")]
    result["summary"] = {
        "experiments": len(rows),
        "completed_runs": db.execute("SELECT COUNT(*) FROM run JOIN exp ON run.xid=exp.id WHERE json_extract(run.payload,'$.status')='completed'").fetchone()[0],
        "explicit_independent_runs": db.execute("SELECT COUNT(*) FROM run JOIN exp ON run.xid=exp.id WHERE json_extract(run.payload,'$.verification_status')='independent_outcome_check'").fetchone()[0],
        "missing_prereg": [x[0] for x in db.execute("SELECT id FROM exp WHERE id NOT IN (SELECT xid FROM pre) ORDER BY id")],
        "link_gaps": sorted(x for x in rows if rows[x]["actual"] != rows[x]["declared"]),
        "added": sorted(x for x in rows if x not in previous),
        "removed": sorted(x for x in previous if x not in rows),
        "changed": sorted(x for x in rows if x in previous and rows[x] != previous[x]),
    }
    return result


def audit(root, candidate, prior):
    expected = reference(root, prior)
    if candidate != expected:
        raise ValueError("candidate differs from independently reconstructed source report")
    return expected


def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("baseline", type=Path)
    p.add_argument("--previous", type=Path)
    args = p.parse_args()
    prior = json.loads(args.previous.read_bytes())["report"]["rows"] if args.previous else {}
    candidate = json.loads(args.candidate.read_bytes())["report"]
    baseline = json.loads(args.baseline.read_bytes())["report"]
    expected = audit(args.root, candidate, prior)
    if baseline != expected:
        raise ValueError("baseline differs from independent report")
    mutations = []
    altered = copy.deepcopy(candidate)
    altered["rows"][next(iter(altered["rows"]))]["status"] = "corrupt"
    mutations.append(altered)
    altered = copy.deepcopy(candidate)
    altered["summary"]["added"].append("fake")
    mutations.append(altered)
    altered = copy.deepcopy(candidate)
    altered["file_hashes"]["runs"] = "0" * 64
    mutations.append(altered)
    rejected = sum(m != expected for m in mutations)
    if rejected != len(mutations):
        raise ValueError("corruption control failed")
    print(json.dumps({"exact": True, "rows": len(expected["rows"]), "corruptions_rejected": rejected}))


if __name__ == "__main__":
    main()
