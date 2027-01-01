"""XES-only retrospective completion chronology; no prediction or row export."""
import io, json, re, resource, time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
from tools.x620_order_admission import ACTIVITIES
from tools.x623_order_xes import XES, XSIZE, XMD5, DATE, attrs, local, fetch, identity
from tools.x624_order_intervals import XSHA

def aware(pair):
    kind, text = pair
    if kind != "date" or not DATE.fullmatch(text):
        raise ValueError("typed date required")
    d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if d.utcoffset() is None:
        raise ValueError("offset required")
    return d.astimezone(timezone.utc), int(d.utcoffset().total_seconds())

def audit(raw):
    if b"\x00" in raw or re.search(br"<!\s*(?:DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("unsafe XML")
    seen, activities = set(), set()
    counts, offsets = Counter(), Counter()
    stack = []
    for action, node in ET.iterparse(io.BytesIO(raw), events=("start", "end")):
        tag = local(node.tag)
        if action == "start":
            if not stack and tag != "log":
                raise ValueError("root")
            if tag == "trace" and (len(stack) != 1 or local(stack[-1].tag) != "log"):
                raise ValueError("nested trace")
            if tag == "event" and (len(stack) != 2 or local(stack[-1].tag) != "trace"):
                raise ValueError("nested event")
            stack.append(node)
            continue
        if tag == "trace":
            kind, case = attrs(node, {"concept:name"}).get("concept:name", (None, None))
            if kind != "string" or not case.strip() or case in seen:
                raise ValueError("case ID")
            seen.add(case)
            rows = []
            for ev in node:
                if local(ev.tag) != "event":
                    continue
                v = attrs(ev, {"concept:name", "start time", "time:timestamp", "lifecycle:transition"})
                kind, activity = v.get("concept:name", (None, None))
                if kind != "string" or activity not in ACTIVITIES or v.get("lifecycle:transition") != ("string", "complete"):
                    raise ValueError("activity/lifecycle")
                start, so = aware(v.get("start time", (None, None)))
                end, eo = aware(v.get("time:timestamp", (None, None)))
                if start > end:
                    raise ValueError("reversed interval")
                rows.append((activity, start, end))
                activities.add(activity)
                offsets[f"start:{so}"] += 1
                offsets[f"end:{eo}"] += 1
            if not rows:
                raise ValueError("empty trace")
            n = len(rows)
            ends = Counter(e for _, _, e in rows)
            ties = n - len(ends)
            counts["events"] += n
            counts["duplicate_intervals"] += n - len(set(rows))
            counts["zero_duration"] += sum(s == e for _, s, e in rows)
            counts["tie_excess"] += ties
            counts["tie_groups"] += sum(k > 1 for k in ends.values())
            counts["tied_cases"] += bool(ties)
            counts["tied_case_events"] += n if ties else 0
            counts["eligible_cases"] += not ties
            counts["eligible_events"] += n if not ties else 0
            decreases = sum(a[2] > b[2] for a,b in zip(rows, rows[1:]))
            counts["file_order_decreases"] += decreases
            counts["file_order_decrease_cases"] += bool(decreases)
            overlaps = sum(max(a[1], b[1]) < min(a[2], b[2]) for a,b in combinations(rows, 2))
            counts["overlap_pairs"] += overlaps
            counts["overlap_cases"] += bool(overlaps)
            stack[-2].remove(node)
            node.clear()
        stack.pop()
    return dict(cases=len(seen), activities=len(activities), offsets=dict(offsets), **counts)

def gates_for(a, replay):
    n = a["events"]
    return [ [a["cases"],n,a["activities"]] == [10000,63836,8],
        sum(a["offsets"].values()) == 2*n,
        a["duplicate_intervals"] == 0,
        a == replay,
        a["eligible_cases"] > 0 and a["eligible_events"] > 0
        and a["eligible_cases"]+a["tied_cases"] == a["cases"]
        and a["eligible_events"]+a["tied_case_events"] == n ]

def main():
    start,cpu = time.monotonic(),time.process_time()
    raw = fetch(XES,XSIZE)
    ident = identity(raw)
    r = dict(source=ident, gates=[ident == dict(bytes=XSIZE,md5=XMD5,sha256=XSHA)]+[False]*5)
    if r["gates"][0]:
        try:
            a = audit(raw)
            r["audit"] = a
            r["gates"][1:] = gates_for(a,audit(raw))
        except (ValueError, ET.ParseError) as e:
            r["hold_reason"] = type(e).__name__
    r["admission"] = "RETROSPECTIVE_COMPLETED_EVENT_ONLY" if all(r["gates"]) else "HOLD"
    r.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print(json.dumps(r,indent=2))
if __name__ == "__main__":
    main()
