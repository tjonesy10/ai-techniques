"""Aggregate calendar ambiguity audit; not source admission."""
import csv
import hashlib
import io
import json
import re
import resource
import time
import urllib.request
from collections import Counter
from datetime import datetime
from tools.x620_order_admission import URL, SIZE, MD5, CAP, ACTIVITIES, bind
from tools.x621_order_diagnostic import SHA

PATTERN = re.compile(r"([0-9]{1,2})([/.-])([0-9]{1,2})\2([0-9]{4})[ T]([0-9]{1,2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]{1,6}))?)?")

def interpret(value):
    match = PATTERN.fullmatch(value)
    if not match:
        return "unsupported_syntax", (None, None)
    a, _, b, year, hour, minute, second, fraction = match.groups()
    candidates = []
    for month, day in ((b, a), (a, b)):
        try:
            candidates.append(datetime(int(year), int(month), int(day), int(hour),
                                       int(minute), int(second or 0), int((fraction or "").ljust(6,"0"))))
        except ValueError:
            candidates.append(None)
    d,m = candidates
    category = ("both_coincident" if d == m else "both_different") if d and m else (
        "day_only" if d else "month_only" if m else "neither_calendar")
    return category, tuple(candidates)

def audit(raw):
    rows = 0
    cases, activities = set(), set()
    hist = [Counter(), Counter()]
    by = [Counter(), Counter()]
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        binding = bind(header)
        for row in reader:
            if len(row) != len(header):
                return {"complete":False,"reason":"width"}
            case, activity, s, e = (row[binding[k]] for k in ("case","activity","start","end"))
            if not case.strip() or activity not in ACTIVITIES:
                return {"complete":False,"reason":"role"}
            rows += 1
            cases.add(case)
            activities.add(activity)
            sc, sv = interpret(s)
            ec, ev = interpret(e)
            hist[0][sc] += 1
            hist[1][ec] += 1
            for i, c in enumerate(by):
                c["valid_start"] += sv[i] is not None
                c["valid_end"] += ev[i] is not None
                c["valid_pair"] += sv[i] is not None and ev[i] is not None
                c["reversed"] += sv[i] is not None and ev[i] is not None and sv[i] > ev[i]
    except (csv.Error, UnicodeError, ValueError):
        return {"complete":False,"reason":"parse"}
    conventions = dict(zip(("day_first","month_first"), by))
    eligible = [name for name,c in conventions.items() if rows and c["valid_pair"] == rows and not c["reversed"]]
    consistent = all(
        c["valid_start"] == sum(hist[0][k] for k in ("both_coincident","both_different",only))
        and c["valid_end"] == sum(hist[1][k] for k in ("both_coincident","both_different",only))
        and max(0,c["valid_start"]+c["valid_end"]-rows) <= c["valid_pair"] <= min(c["valid_start"],c["valid_end"])
        and 0 <= c["reversed"] <= c["valid_pair"]
        for c,only in zip(by,("day_only","month_only")))
    return dict(complete=True,rows=rows,cases=len(cases),activities=len(activities),
                start_classes=dict(hist[0]),end_classes=dict(hist[1]),conventions=conventions,
                counts_consistent=consistent,candidate=eligible[0] if len(eligible)==1 else None,
                timezone="unqualified",admission="HOLD")

def main():
    wall,cpu=time.monotonic(),time.process_time()
    with urllib.request.urlopen(URL,timeout=60) as f:
        raw=f.read(CAP+1)
    identity=dict(bytes=len(raw),md5=hashlib.md5(raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())
    match=identity==dict(bytes=SIZE,md5=MD5,sha256=SHA)
    result=dict(identity=identity,gates=[match,False,False,False,False,False])
    if match:
        a=audit(raw)
        result["audit"]=a
        if a.get("complete"):
            result["gates"][1:]=[(a["rows"],a["cases"],a["activities"])==(63836,10000,8),
                sum(a["start_classes"].values())==sum(a["end_classes"].values())==a["rows"],
                a["counts_consistent"],a==audit(raw),a["candidate"] is not None]
    result.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-wall,
                  peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
