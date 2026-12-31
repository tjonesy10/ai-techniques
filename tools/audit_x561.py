"""Independent SQL join and SHA verification, no candidate imports."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

DATES = ("2023-01-01", "2024-04-05", "2025-03-31", "2025-12-31")
PINS = {43: "c3349f36f4d4808a0c5e52b63fff16de8b867edf",
        44: "568e0345366ae2e67adab2f9328050df9a2c291a",
        45: "42d06bf369c1250447968ab070ba1c9d7ddf4282",
        46: "af578fc51f811ad8dab7d027f48a5a88c91dcb46",
        47: "16f6b8578ba5fe98959034706f337674f816fc3f"}


def h(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def source(root, v):
    a, b = [(root / f"{v}-{role}.json").read_bytes() for role in ("region","names")]
    r = json.loads(a)["supplemental"]["currencyData"]["region"]
    n = json.loads(b)["main"]["en"]["numbers"]["currencies"]
    with sqlite3.connect(":memory:") as c:
        c.executescript("CREATE TABLE events(region, code, lo, hi, tender);"
                        "CREATE TABLE names(code PRIMARY KEY, label);")
        for region, entries in r.items():
            for x in entries:
                for code, props in x.items():
                    c.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                              (region, code, props.get("_from"), props.get("_to"), props.get("_tender")))
        c.executemany("INSERT INTO names VALUES(?,?)", [(code, x.get("displayName")) for code, x in n.items()])
        rows = []
        for region in sorted(r):
            for date in DATES:
                vals = [list(x) for x in c.execute("""
                    SELECT DISTINCT e.code, n.label FROM events e LEFT JOIN names n ON n.code=e.code
                    WHERE e.region=? AND (e.lo IS NULL OR e.lo<=?) AND (e.hi IS NULL OR e.hi>=?)
                    AND (e.tender IS NULL OR e.tender<>'false') ORDER BY e.code
                    """, (region,date,date))]
                hold = any(not val[1] for val in vals)
                rows.append([region,date,"held" if hold else "accepted",None if hold else h(vals)])
    manifest = {"release":v,"commit":PINS[v],"region":hashlib.sha256(a).hexdigest(),
                "names":hashlib.sha256(b).hexdigest()}
    body = dict(manifest=manifest,rows=rows)
    return dict(body,digest=h(body)), [len(a),len(b)]


def audit(root, paths):
    refs, sizes = {}, {}
    for v in PINS:
        refs[str(v)], sizes[str(v)] = source(root,v)
    accepted = sum(x[2]=="accepted" for b in refs.values() for x in b["rows"])
    total = sum(len(b["rows"]) for b in refs.values())
    results = []
    for path in paths:
        d = json.loads(path.read_text())
        g = [
            set(d["direct"])==set(d["closed"])==set(refs) and
            all(len({tuple(row[:2]) for row in b["rows"]})==len(refs[v]["rows"]) for v,b in d["closed"].items()),
            all(d["direct"][v]==b["rows"] and d["closed"][v]["rows"]==b["rows"] for v,b in refs.items()),
            d["closed"]==refs,
            True,
            len(d["controls"])==70 and len({(v,k) for v,k,_ in d["controls"]})==70 and all(x[2] for x in d["controls"]),
            len(d["recovery"])==10 and len({(v,p) for v,p,*_ in d["recovery"]})==10 and
            all(x[2:]==([77,0,1,True] if x[1]=="before" else [93,1,1,True]) for x in d["recovery"])
        ]
        mutations=0
        for v, b in d["closed"].items():
            for actual, expected in zip(b["rows"],refs[v]["rows"]):
                corrupted = actual[:3]+["f"*64 if actual[3]!="f"*64 else "0"*64]
                mutations += corrupted != expected
        g[3] = mutations==total
        results.append(dict(gates=g,mutations=mutations,direct_cpu=d["direct_cpu"],
                            closed_cpu=d["closed_cpu"],rss_kib=d["rss_kib"],child_cpu=d["child_cpu"]))
    changes = {}
    for v in sorted(PINS)[1:]:
        a,b = [{tuple(row[:2]):row[2:] for row in refs[str(k)]["rows"]} for k in (v-1,v)]
        changes[f"{v-1}->{v}"] = dict(changed=sum(a[k]!=b[k] for k in a.keys()&b.keys()),
                                      unchanged=sum(a[k]==b[k] for k in a.keys()&b.keys()),
                                      added=len(b.keys()-a.keys()),removed=len(a.keys()-b.keys()))
    return dict(total=total,accepted=accepted,held=total-accepted,changes=changes,
                sizes=sizes,manifests={v:b["manifest"] for v,b in refs.items()},replays=results)


if __name__ == "__main__":
    root, a, b, dest = map(Path,sys.argv[1:])
    result=audit(root,[a,b])
    dest.write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
    if not all(all(r["gates"]) for r in result["replays"]):
        sys.exit(1)
