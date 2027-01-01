"""Aggregate-only classification; intentionally does not repair X620."""
import csv
import hashlib
import io
import json
import re
import time
import resource
import urllib.request
from collections import Counter
from tools.x620_order_admission import URL, SIZE, MD5, CAP, ACTIVITIES, bind, timestamp, census

SHA = "672dbb9cbf66979914f201123d6bb5ff7332a61e810cfa74dd17809b48a47727"

def time_class(v):
    try:
        t = timestamp(v)
        return ("valid_aware" if t.tzinfo is not None else "valid_naive"), t
    except (ValueError, OverflowError):
        pass
    s = v.strip()
    if not s:
        return "blank", None
    if s != v:
        try:
            timestamp(s)
            return "stripped_iso_accepted", None
        except (ValueError, OverflowError):
            pass
    if re.match(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", s):
        return "iso_like_rejected", None
    if re.match(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}[T ]\d{1,2}:\d{2}", s):
        return "year_first_time", None
    if re.match(r"^\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}[T ]\d{1,2}:\d{2}", s):
        return "day_or_month_first_time", None
    if re.fullmatch(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}", s):
        return "date_only", None
    if re.fullmatch(r"[+-]?\d+(\.\d+)?", s):
        return "numeric", None
    return "other", None

def diagnose(raw):
    errors, starts, ends = Counter(), Counter(), Counter()
    canonical = {x.casefold() for x in ACTIVITIES}
    awareness = set()
    rows = rectangular = rejected = normalized_activity = 0
    first = None
    complete = False
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    except UnicodeError:
        return {"complete":False,"failure":"utf8"}
    try:
        header = next(reader, [])
        binding = bind(header)
    except (ValueError,csv.Error):
        return {"complete":False,"failure":"header"}
    try:
        for row in reader:
            rows += 1
            bad = []
            if len(row) != len(header):
                bad.append("row_width")
            else:
                rectangular += 1
                case, activity, start, end = (row[binding[k]] for k in ("case","activity","start","end"))
                if not case.strip():
                    bad.append("blank_case")
                if activity not in ACTIVITIES:
                    bad.append("unknown_activity")
                    normalized_activity += activity.strip().casefold() in canonical
                sc,s = time_class(start)
                ec,e = time_class(end)
                starts[sc] += 1
                ends[ec] += 1
                if s is None: bad.append("start_timestamp")
                if e is None: bad.append("end_timestamp")
                if s is not None and e is not None:
                    a,b = s.tzinfo is not None, e.tzinfo is not None
                    awareness.update((a,b))
                    if a != b: bad.append("mixed_row_awareness")
                    if len(awareness)>1: bad.append("mixed_global_awareness")
                    if a==b and s>e: bad.append("reversed_interval")
            if bad:
                errors.update(bad)
                rejected += 1
                if first is None: first={"row_ordinal":rows,"category":bad[0]}
        complete=True
    except csv.Error:
        errors["malformed_csv"] += 1
    return dict(complete=complete,rows=rows,rectangular=rectangular,rejected_rows=rejected,
                errors=dict(errors),start_classes=dict(starts),end_classes=dict(ends),
                unknown_activity_normalized_match=normalized_activity,first_rejection=first,
                awareness_classes=len(awareness))

def main():
    wall,cpu=time.monotonic(),time.process_time()
    with urllib.request.urlopen(URL,timeout=60) as f: raw=f.read(CAP+1)
    ident=dict(bytes=len(raw),md5=hashlib.md5(raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())
    match=ident==dict(bytes=SIZE,md5=MD5,sha256=SHA)
    out=dict(identity=ident,gates=[match,False,False,False,False,False])
    if match:
        d=diagnose(raw)
        out["diagnostic"]=d
        original_rejected=False
        try: census(raw)
        except (ValueError,csv.Error,UnicodeError): original_rejected=True
        out["original_rejected"]=original_rejected
        if d.get("complete"):
            out["gates"][1:]=[True,d["rows"]==63836,
                sum(d["start_classes"].values())==sum(d["end_classes"].values())==d["rectangular"],
                original_rejected and d["rejected_rows"]>0,d==diagnose(raw)]
    out.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-wall,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
