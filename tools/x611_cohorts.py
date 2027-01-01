"""Metadata-only document cohorts from the pinned XES, no labels."""
from collections import Counter
from dataclasses import dataclass
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import resource
import tempfile
import time
import urllib.request
from urllib.parse import urlsplit
from xml.parsers import expat

from x610_xes_census import Census, Rejected, fingerprint, refuse, tag, now, META, IDENTITY
from x608_archive import ROOT, CHUNK, SameHost, digest

OUT = ROOT / "runs/X611-dev-001/cohorts.json"
UTC = dt.timezone.utc
NAMES = ("fit", "repair", "assessment", "tie_hold", "crossing_hold")


@dataclass
class Group:
    lo: dt.datetime
    hi: dt.datetime
    traces: int
    events: int
    ambiguous: bool


class GroupCensus(Census):
    def __init__(self):
        super().__init__()
        self.groups = {}

    def end(self, name):
        if tag(name) == "trace":
            t = self.trace
            doc = t["fields"].get("Purchasing Document")
            if not doc or doc[0] not in ("string", "int") or not doc[1]:
                raise Rejected("invalid_document")
            if not t["events"] or len(t["times"]) + t["ties"] != t["events"]:
                raise Rejected("incomplete_trace_time")
            key = fingerprint(doc[1])
            low, high = min(t["times"]), max(t["times"])
            ambiguous = bool(t["ties"] or t["decreases"])
            g = self.groups.get(key)
            if g:
                g.lo, g.hi = min(g.lo, low), max(g.hi, high)
                g.traces += 1
                g.events += t["events"]
                g.ambiguous |= ambiguous
            else:
                self.groups[key] = Group(low, high, 1, t["events"], ambiguous)
        super().end(name)


def parse(stream):
    c = GroupCensus()
    parser = expat.ParserCreate(namespace_separator="|")
    parser.StartElementHandler, parser.EndElementHandler = c.start, c.end
    parser.CharacterDataHandler = c.text
    parser.StartDoctypeDeclHandler = parser.EntityDeclHandler = refuse
    parser.ExternalEntityRefHandler = parser.ProcessingInstructionHandler = refuse
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    total, sha = 0, hashlib.sha256()
    while block := stream.read(CHUNK):
        total += len(block)
        if total > 730000000:
            raise Rejected("expanded_cap")
        sha.update(block)
        parser.Parse(block, False)
    parser.Parse(b"", True)
    return c, c.finish(), {"bytes": total, "sha256": sha.hexdigest()}


def midnight(x):
    return dt.datetime.combine(x.astimezone(UTC).date(), dt.time(), tzinfo=UTC)


def cuts(groups):
    starts = sorted(g.lo for g in groups.values())
    a, b = (midnight(starts[len(starts)*i//5]) for i in (3, 4))
    if a >= b:
        raise Rejected("nonincreasing_cuts")
    return a, b


def classify(g, a, b):
    if g.ambiguous:
        return "tie_hold"
    low = int(g.lo >= a) + int(g.lo >= b)
    high = int(g.hi >= a) + int(g.hi >= b)
    return NAMES[low] if low == high else "crossing_hold"


def reference(g, a, b):
    if g.ambiguous:
        return "tie_hold"
    if g.hi < a:
        return "fit"
    if a <= g.lo <= g.hi < b:
        return "repair"
    if b <= g.lo:
        return "assessment"
    return "crossing_hold"


def partition(groups):
    a, b = cuts(groups)
    members = {n: [] for n in NAMES}
    totals = {n: Counter(documents=0, traces=0, events=0) for n in NAMES}
    agreement = True
    for key, g in groups.items():
        name = classify(g, a, b)
        agreement &= name == reference(g, a, b) and g.lo <= g.hi
        members[name].append(key)
        totals[name].update(documents=1, traces=g.traces, events=g.events)
    hashes = {n: hashlib.sha256(b"".join(sorted(vals))).hexdigest()
              for n, vals in members.items()}
    replay = {n: hashlib.sha256() for n in NAMES}
    for key in sorted(groups):
        replay[reference(groups[key], a, b)].update(key)
    hashes_ok = all(hashes[n] == replay[n].hexdigest() for n in NAMES)
    conserved = (sum(len(v) for v in members.values()) == len(groups) ==
                 len(set().union(*map(set, members.values()))) and
                 sum(t["traces"] for t in totals.values()) == sum(g.traces for g in groups.values()) and
                 sum(t["events"] for t in totals.values()) == sum(g.events for g in groups.values()))
    return {"utc_cut_days": [a.date().isoformat(), b.date().isoformat()],
            "cohorts": {n: dict(totals[n], membership_sha256=hashes[n]) for n in NAMES},
            "conserved": conserved, "classification_agreement": agreement,
            "membership_replay": hashes_ok}


def run():
    pin = json.loads(IDENTITY.read_text())
    meta = json.loads(META.read_text())
    prior = json.loads((ROOT/"runs/X610-dev-001/census.json").read_text())
    r = {"started_at": now(), "gates": [False]*6, "score_rows": 0,
         "raw_bytes_published": 0, "next_event_labels_created": 0}
    start = time.monotonic()
    try:
        if pin["verdict"] != "ADMIT" or not all(pin["gates"]) or pin["url"] != meta["compressed_url"] or prior["verdict"] != "ADMIT_SHAPE":
            raise Rejected("prior_admission_invalid")
        with tempfile.TemporaryDirectory(prefix="bpi-cohorts-") as td:
            path = Path(td)/"source.gz"
            opener = urllib.request.build_opener(SameHost())
            req = urllib.request.Request(pin["url"], headers={"Accept-Encoding":"identity", "User-Agent":"Research cohort admission"})
            with opener.open(req, timeout=30) as response:
                if response.status != 200 or urlsplit(response.geturl()).scheme != "https" or urlsplit(response.geturl()).hostname != urlsplit(pin["url"]).hostname:
                    raise Rejected("source_response")
                with path.open("wb") as f:
                    r["compressed"] = digest(response, 20000000, f)
            if r["compressed"] != pin["compressed"]:
                raise Rejected("compressed_identity_mismatch")
            with gzip.open(path, "rb") as f:
                if digest(f, 730000000) != pin["expanded"]:
                    raise Rejected("expanded_identity_mismatch")
            with gzip.open(path, "rb") as f:
                c, summary, replay = parse(f)
            r["gates"][0] = replay == {k:pin["expanded"][k] for k in ("bytes","sha256")}
            r["gates"][1] = summary == prior["census"] and set(c.groups) == c.documents
            if not all(r["gates"][:2]):
                raise Rejected("prior_census_mismatch")
            r.update(partition(c.groups))
            r["gates"][2] = r["conserved"]
            r["gates"][3] = r["classification_agreement"]
            r["gates"][4] = all(r["cohorts"][n]["documents"] >= 1000 for n in NAMES[:3])
        r["gates"][5] = r["membership_replay"]
    except (Rejected, expat.ExpatError, OSError, ValueError) as exc:
        r["failure_code"] = str(exc) if isinstance(exc, Rejected) else type(exc).__name__
    r["wall_s"] = time.monotonic() - start
    u = resource.getrusage(resource.RUSAGE_SELF)
    r["cpu_s"], r["peak_rss_kib"] = u.ru_utime + u.ru_stime, u.ru_maxrss
    r["completed_at"] = now()
    r["verdict"] = "ADMIT_COHORTS" if all(r["gates"]) and r["cpu_s"] <= 180 else "HOLD"
    OUT.write_text(json.dumps(r, indent=2)+"\n")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (180,185))
    run()
