"""Strict aggregate-only admission of the published synthetic order log."""
import csv
import hashlib
import io
import json
import re
import resource
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

URL = "https://zenodo.org/api/records/22641859/files/event_log-10000-orders.csv/content"
SIZE, MD5 = 6127876, "06ab51890efebe7642d58d8258b54551"
CAP = 16 * 1024 * 1024
ACTIVITIES = set("place order|send invoice|send reminder|pay|prepare delivery|make delivery|confirm payment|cancel order".split("|"))
ALIASES = {
    "case": {"case", "caseid", "caseidentifier", "order", "orderid", "caseconceptname"},
    "activity": {"activity", "activityname", "conceptname", "event", "eventname"},
    "start": {"start", "starttime", "starttimestamp", "timestart", "eventstart", "startdate"},
    "end": {"end", "endtime", "endtimestamp", "timeend", "eventend", "enddate", "completetimestamp", "completiontime", "timetimestamp"},
}

def normalize(s):
    return re.sub(r"[^a-z0-9]", "", s.casefold())

def bind(header):
    if not header or not all(x.strip() for x in header) or len(set(header)) != len(header):
        raise ValueError("invalid header")
    result = {}
    for role, aliases in ALIASES.items():
        matches = [i for i, h in enumerate(header) if normalize(h) in aliases]
        if len(matches) != 1:
            raise ValueError("missing or ambiguous " + role)
        result[role] = matches[0]
    if len(set(result.values())) != len(result):
        raise ValueError("overlapping binding")
    return result

def timestamp(v):
    # Require an actual calendar date and time, not a date-only stamp.
    if not re.match(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", v):
        raise ValueError("timestamp syntax")
    d = datetime.fromisoformat(v.replace("Z", "+00:00"))
    return d.astimezone(timezone.utc) if d.utcoffset() is not None else d

def census(raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    binding = bind(header)
    groups = defaultdict(list)
    counts, seen, awareness = Counter(), set(), set()
    n = duplicates = decreases = 0
    last = {}
    for row in reader:
        if len(row) != len(header):
            raise ValueError("ragged row")
        case, activity, start, end = (row[binding[k]] for k in ("case","activity","start","end"))
        if not case.strip() or activity not in ACTIVITIES:
            raise ValueError("empty case or unknown activity")
        s, e = timestamp(start), timestamp(end)
        awareness.update((s.tzinfo is not None, e.tzinfo is not None))
        if len(awareness) != 1 or s > e:
            raise ValueError("inconsistent timestamp")
        key = (case, activity, s, e)
        duplicates += key in seen
        seen.add(key)
        decreases += case in last and e < last[case]
        last[case] = e
        counts[activity] += 1
        groups[case].append((s,e))
        n += 1
    tied_groups = tied_rows = tied_cases = overlap = 0
    for events in groups.values():
        ties = [k for k in Counter(e for s,e in events).values() if k > 1]
        tied_groups += len(ties)
        tied_rows += sum(ties)
        tied_cases += bool(ties)
        horizon = None
        for s,e in sorted(events):
            if s == e:
                continue
            overlap += horizon is not None and s < horizon
            horizon = e if horizon is None else max(horizon,e)
    return dict(header=header, binding={k:header[v] for k,v in binding.items()}, rows=n,
                cases=len(groups), activities=len(counts), projected_duplicates=duplicates,
                completion_tie_groups=tied_groups, completion_tie_rows=tied_rows, completion_tie_cases=tied_cases,
                overlapping_starts=overlap, file_completion_decreases=decreases,
                timezone_aware=next(iter(awareness), None))

def main():
    start, cpu = time.monotonic(), time.process_time()
    with urllib.request.urlopen(URL, timeout=60) as response:
        raw = response.read(CAP+1)
    identity=dict(bytes=len(raw), md5=hashlib.md5(raw).hexdigest(), sha256=hashlib.sha256(raw).hexdigest())
    gate1=identity["bytes"]==SIZE and identity["md5"]==MD5
    metrics=dict(identity=identity, gates=[gate1,False,False,False,False,False])
    if gate1:
        try:
            a=census(raw)
            metrics["census"]=a
            metrics["gates"][1:]=[True, (a["rows"],a["cases"],a["activities"])==(63836,10000,8),
                                  a["timezone_aware"] is not None, a["projected_duplicates"]==0, a==census(raw)]
        except (ValueError, csv.Error, UnicodeError) as e:
            # Never emit row content (including parsing exceptions).
            metrics["hold_reason"]=type(e).__name__
            try:
                metrics["header"]=next(csv.reader(io.StringIO(raw.decode("utf-8-sig")),strict=True),[])
            except (ValueError,csv.Error,UnicodeError):
                pass
    metrics.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,
                   peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(metrics,indent=2))
if __name__=="__main__":
    main()
