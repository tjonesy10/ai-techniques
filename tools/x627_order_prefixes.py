"""Source-bound historical prefix extraction, never model selection or scoring."""
import hashlib
import io
import json
import resource
import time
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass

from tools.x626_order_cohorts import ROOT, NAMES, parse, partition, cuts, classify
from tools.x625_order_chronology import audit, aware
from tools.x623_order_xes import XES, XSIZE, XMD5, attrs, local, fetch, identity
from tools.x624_order_intervals import XSHA
from tools.x620_order_admission import ACTIVITIES

SELECTED = NAMES[:2]

@dataclass(frozen=True)
class Observation:
    history: tuple[str, ...]
    elapsed_us: int
    since_previous_us: int

def micros(delta):
    return (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds

def examples(events):
    # Only already-completed events enter the observation; the target is separate.
    h = []
    first = previous = None
    for activity, instant in events:
        if activity not in ACTIVITIES or (previous is not None and instant <= previous):
            raise ValueError("invalid completion")
        if h:
            yield Observation(tuple(h), micros(previous-first),
                              last_gap), activity
        else:
            first = instant
        last_gap = micros(instant-previous) if previous is not None else 0
        h.append(activity)
        previous = instant

def read_selected(raw, cases, selected):
    """Requires exact identity and complete X625 audit before calling."""
    seen = set()
    root = None
    for action, node in ET.iterparse(io.BytesIO(raw), events=("start","end")):
        if root is None:
            root = node
        if action != "end" or local(node.tag) != "trace":
            continue
        kind, cid = attrs(node, {"concept:name"})["concept:name"]
        key = hashlib.sha256(cid.encode()).digest()
        if kind != "string" or key not in cases or key in seen:
            raise ValueError("case mismatch")
        seen.add(key)
        if key in selected:
            events = []
            for ev in node:
                if local(ev.tag) == "event":
                    f = attrs(ev, {"concept:name","time:timestamp"})
                    kind, activity = f["concept:name"]
                    instant, offset = aware(f["time:timestamp"])
                    if kind != "string" or activity not in ACTIVITIES or offset != 0:
                        raise ValueError("selected field")
                    events.append((activity,instant))
            c = cases[key]
            if len(events) != c.count or events[0][1] != c.lo or events[-1][1] != c.hi:
                raise ValueError("selected metadata mismatch")
            yield key,selected[key],events
        root.remove(node)
        node.clear()
    if seen != set(cases):
        raise ValueError("case coverage")

def summarize(records):
    counts = {n:Counter() for n in SELECTED}
    members = {n:set() for n in SELECTED}
    digests = {n:hashlib.sha256() for n in SELECTED}
    reference_ok = True
    for key,n,events in records:
        if n not in SELECTED or key in members[n]:
            raise ValueError("unexpected cohort/duplicate")
        members[n].add(key)
        c=counts[n]
        c.update(cases=1, events=len(events))
        c.update({f"reference_suffix{k}":max(0,len(events)-k) for k in (1,2,3)})
        digests[n].update(key+len(events).to_bytes(4,"big"))
        for i,(obs,target) in enumerate(examples(events),1):
            activities,times=zip(*events[:i])
            reference_ok &= (obs.history==activities and target==events[i][0]
                and obs.elapsed_us==micros(times[-1]-times[0])
                and obs.since_previous_us==(micros(times[-1]-times[-2]) if i>1 else 0))
            c["labels"]+=1
            for k in (1,2,3):
                c[f"suffix{k}"]+=len(obs.history)>=k
            # Commit to the actual extracted observations and outcomes, not export them.
            row=json.dumps([obs.history,obs.elapsed_us,obs.since_previous_us,target],
                           separators=(",",":")).encode()
            digests[n].update(len(row).to_bytes(4,"big")+row)
    return {n:dict(counts[n],membership_sha256=hashlib.sha256(b"".join(sorted(members[n]))).hexdigest(),
                   prefix_digest=digests[n].hexdigest()) for n in SELECTED}, reference_ok

def main():
    start,cpu=time.monotonic(),time.process_time()
    prev=json.loads((ROOT/"runs/X626-dev-001/receipt.json").read_text())
    chron=json.loads((ROOT/"runs/X625-dev-001/receipt.json").read_text())
    r=dict(gates=[False]*6,raw_rows_published=0,scores=0,assessment_sequences_captured=0)
    try:
        raw=fetch(XES,XSIZE)
        r["source"]=identity(raw)
        r["gates"][0]=r["source"]==dict(bytes=XSIZE,md5=XMD5,sha256=XSHA)
        if r["gates"][0] and all(chron["gates"]) and all(prev["gates"]) and audit(raw)==chron["audit"]:
            cases=parse(raw); p=partition(cases)
            r["gates"][1]=all(p[k]==prev[k] for k in p)
            if r["gates"][1]:
                a,b=cuts(cases)
                selected={key:n for key,c in cases.items() if (n:=classify(c,a,b)) in SELECTED}
                def run(): return summarize(read_selected(raw,cases,selected))
                counts,ok=run()
                r["counts"]=counts
                r["gates"][2]=all(all(counts[n][k]==p["cohorts"][n][k] for k in ("cases","events","membership_sha256")) for n in SELECTED)
                r["gates"][3]=all(counts[n]["labels"]==counts[n]["events"]-counts[n]["cases"]>=1000 for n in SELECTED)
                r["gates"][4]=ok and all(all(counts[n][f"suffix{k}"]==counts[n][f"reference_suffix{k}"] for k in (1,2,3)) for n in SELECTED)
                r["gates"][5]=(counts,ok)==run()
    except (ValueError, KeyError, ET.ParseError, OSError) as exc:
        r["hold_reason"]=type(exc).__name__
    r.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,
             peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    r["admission"]="ADMIT_PREFIXES" if all(r["gates"]) and r["cpu_s"]<=60 and r["wall_s"]<=120 else "HOLD"
    print(json.dumps(r,indent=2))

if __name__=="__main__":
    main()
