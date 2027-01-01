"""Freeze case-time cohorts, without activity sequences or prediction labels."""
import hashlib
import io
import json
import resource
import time
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tools.x625_order_chronology import audit, aware
from tools.x623_order_xes import XES, XSIZE, XMD5, attrs, local, fetch, identity
from tools.x624_order_intervals import XSHA

NAMES = ("fit", "repair", "assessment", "tie_hold", "crossing_hold")
ROOT = Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Case:
    lo: object
    hi: object
    count: int
    tied: bool

def parse(raw):
    # Caller must first pass X625's strict structural, safety, interval census.
    cases = {}
    for event, node in ET.iterparse(io.BytesIO(raw), events=("start", "end")):
        if event == "start":
            if not cases and local(node.tag) == "log":
                root = node
            continue
        if local(node.tag) != "trace":
            continue
        kind, case = attrs(node, {"concept:name"})["concept:name"]
        key = hashlib.sha256(case.encode("utf-8")).digest()
        if kind != "string" or not case.strip() or key in cases:
            raise ValueError("invalid case identity")
        ends = [aware(attrs(ev, {"time:timestamp"})["time:timestamp"])[0]
                for ev in node if local(ev.tag) == "event"]
        if not ends:
            raise ValueError("empty case")
        cases[key] = Case(min(ends), max(ends), len(ends), len(set(ends)) != len(ends))
        root.remove(node)
        node.clear()
    return cases

def cuts(cases):
    starts = sorted(c.lo for c in cases.values() if not c.tied)
    if not starts:
        raise ValueError("empty eligible population")
    a,b = (starts[len(starts)*i//5] for i in (3,4))
    if a >= b:
        raise ValueError("nonincreasing cuts")
    return a,b

def classify(c,a,b):
    if c.tied:
        return "tie_hold"
    if c.hi < a:
        return "fit"
    if a <= c.lo and c.hi < b:
        return "repair"
    if b <= c.lo:
        return "assessment"
    return "crossing_hold"

def reference(c,a,b):
    if c.tied:
        return "tie_hold"
    i = int(c.lo >= a) + int(c.lo >= b)
    j = int(c.hi >= a) + int(c.hi >= b)
    return NAMES[i] if i == j else "crossing_hold"

def partition(cases):
    a,b = cuts(cases)
    members = {n: [] for n in NAMES}
    events = Counter()
    agreement = True
    for k,c in cases.items():
        n = classify(c,a,b)
        agreement &= n == reference(c,a,b) and c.lo <= c.hi
        members[n].append(k)
        events[n] += c.count
    ranges = {n:(min(cases[k].lo for k in members[n]), max(cases[k].hi for k in members[n]))
              for n in NAMES[:3] if members[n]}
    separated = len(ranges) == 3 and ranges["fit"][1] < ranges["repair"][0] and ranges["repair"][1] < ranges["assessment"][0]
    conserved = (sum(map(len,members.values())) == len(cases) == len(set().union(*(set(v) for v in members.values())))
                 and sum(events.values()) == sum(c.count for c in cases.values()))
    return dict(cut_utc=[a.isoformat(),b.isoformat()], cohorts={
        n:dict(cases=len(members[n]), events=events[n],
               membership_sha256=hashlib.sha256(b"".join(sorted(members[n]))).hexdigest())
        for n in NAMES}, conserved=conserved, classification_agreement=agreement, strictly_separated=separated)

def main():
    start,cpu = time.monotonic(),time.process_time()
    prior=json.loads((ROOT/"runs/X625-dev-001/receipt.json").read_text())
    r=dict(gates=[False]*6, raw_rows_published=0, modeling_labels=0, scores=0)
    try:
        raw=fetch(XES,XSIZE)
        r["source"]=identity(raw)
        r["gates"][0]=r["source"]==dict(bytes=XSIZE,md5=XMD5,sha256=XSHA)
        if r["gates"][0] and all(prior["gates"]) and audit(raw)==prior["audit"]:
            cases=parse(raw)
            p=partition(cases)
            r.update(p)
            a=prior["audit"]
            ties=p["cohorts"]["tie_hold"]
            r["gates"][1]=len(cases)==a["cases"] and sum(c.count for c in cases.values())==a["events"] and (ties["cases"],ties["events"])==(a["tied_cases"],a["tied_case_events"])
            r["gates"][2]=p["conserved"]
            r["gates"][3]=p["classification_agreement"] and p["strictly_separated"]
            r["gates"][4]=all(p["cohorts"][n]["cases"]>=500 for n in NAMES[:3])
            r["gates"][5]=p==partition(parse(raw))
    except (ValueError, ET.ParseError, OSError, KeyError) as e:
        r["hold_reason"]=type(e).__name__
    r.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    r["admission"]="ADMIT_COHORTS" if all(r["gates"]) and r["cpu_s"]<=60 and r["wall_s"]<=120 else "HOLD"
    print(json.dumps(r,indent=2))

if __name__=="__main__":
    main()
