"""Version-bound local currency metadata report, no external effects."""
import datetime
import hashlib
import json
import os
import sqlite3

PINS = {43: "c3349f36f4d4808a0c5e52b63fff16de8b867edf",
        44: "568e0345366ae2e67adab2f9328050df9a2c291a",
        45: "42d06bf369c1250447968ab070ba1c9d7ddf4282",
        46: "af578fc51f811ad8dab7d027f48a5a88c91dcb46",
        47: "16f6b8578ba5fe98959034706f337674f816fc3f"}

DATES = ("2023-01-01", "2024-04-05", "2025-03-31", "2025-12-31")


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(release, raw_region, raw_names):
    a, b = json.loads(raw_region), json.loads(raw_names)
    supp, en = a["supplemental"], b["main"]["en"]
    if (supp["version"]["_cldrVersion"] != str(release)
            or en["identity"]["version"]["_cldrVersion"] != str(release)
            or en["identity"]["language"] != "en"):
        raise ValueError("release/locale mismatch")
    return supp["currencyData"]["region"], en["numbers"]["currencies"]


def report(regions, names):
    rows = []
    for region, records in sorted(regions.items()):
        events = []
        for item in records:
            for code, entry in item.items():
                low = entry.get("_from", "0001-01-01")
                high = entry.get("_to", "9999-12-31")
                for value in (low, high):
                    if datetime.date.fromisoformat(value).isoformat() != value:
                        raise ValueError("invalid date")
                events.append((code, low, high, entry.get("_tender") != "false"))
        for date in DATES:
            codes = sorted({code for code, lo, hi, tender in events
                            if tender and lo <= date <= hi})
            values = [[code, names.get(code, {}).get("displayName")] for code in codes]
            held = any(not isinstance(value, str) or not value for _, value in values)
            rows.append([region, date, "held" if held else "accepted",
                         digest(values) if not held else None])
    return rows


def acquire(release, manifest, raw_region, raw_names):
    if (type(release) is not int or set(manifest) != {"release", "commit", "region", "names"}
            or manifest["release"] != release or manifest["commit"] != PINS.get(release) or raw_region is None or raw_names is None
            or sha(raw_region) != manifest["region"] or sha(raw_names) != manifest["names"]):
        raise ValueError("source manifest mismatch")
    rows = report(*parse(release, raw_region, raw_names))
    body = {"manifest": manifest, "rows": rows}
    return dict(body, digest=digest(body))


def publish(path, body, crash=None):
    # Caller is trusted acquisition adapter; verify the generated envelope.
    if set(body) != {"manifest", "rows", "digest"} or body["digest"] != digest(
            {k: body[k] for k in ("manifest", "rows")}):
        raise ValueError("batch envelope")
    release = body["manifest"]["release"]
    payload = canonical(body)
    conn = sqlite3.connect(path)
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS report(release INTEGER PRIMARY KEY, body TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON report
        BEGIN SELECT RAISE(ABORT,'immutable'); END;
        CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON report
        BEGIN SELECT RAISE(ABORT,'immutable'); END;
        """)
        conn.execute("BEGIN IMMEDIATE")
        prev = conn.execute("SELECT body FROM report WHERE release=?", (release,)).fetchone()
        if prev is not None and prev != (payload,):
            raise ValueError("conflicting batch")
        if prev is None:
            conn.execute("INSERT INTO report VALUES(?,?)", (release, payload))
        if crash == "before":
            os._exit(77)
        conn.commit()
        if crash == "after":
            os._exit(93)
        row = conn.execute("SELECT body FROM report WHERE release=?", (release,)).fetchone()
        if row != (payload,):
            raise ValueError("readback")
        return json.loads(row[0])
    finally:
        conn.close()
