"""Bounded, privacy-minimal XES shape census. No label export or scoring."""
from collections import Counter
import datetime as dt
import gzip
import hashlib
import json
import resource
import tempfile
import time
import urllib.request
from urllib.parse import urlsplit
from xml.parsers import expat

from x608_archive import CHUNK, ROOT, SameHost, digest

OUT = ROOT / "runs/X610-dev-001/census.json"
IDENTITY = ROOT / "runs/X608-dev-001/identity.json"
META = ROOT / "runs/X607-dev-001/metadata.json"
NS = "http://www.xes-standard.org/"
TYPES = frozenset("string date int float boolean id list container".split())
KNOWN = {"concept:name", "time:timestamp", "Purchasing Document"}
CAPS = {"trace": 300000, "event": 2000000, "attributes": 20000000,
        "depth": 12, "value": 65536, "attributes_per_record": 128}
EXPECTED = {"trace": 251734, "event": 1595923, "activity_distinct": 42,
            "document_distinct": 76349}


class Rejected(ValueError):
    """Fixed reason codes only; never interpolate source values."""


def refuse(*_):
    raise Rejected("prohibited_xml_construct")


def fingerprint(value):
    return hashlib.sha256(value.encode("utf-8")).digest()


def tag(name):
    if "|" not in name:
        return name
    if name.startswith(NS + "|"):
        return name[len(NS)+1:]
    raise Rejected("unexpected_namespace")


class Census:
    def __init__(self):
        self.stack = []
        self.counts = Counter()
        self.shape = Counter()
        self.trace_ids = set()
        self.documents = set()
        self.activities = set()
        self.record = {}
        self.trace = None
        self.ts = None

    def start(self, name, attrs):
        t = tag(name)
        parent = self.stack[-1] if self.stack else None
        if len(self.stack) >= CAPS["depth"] or len(attrs) > 20:
            raise Rejected("xml_shape_cap")
        if any(len(v) > CAPS["value"] for v in attrs.values()):
            raise Rejected("xml_value_cap")
        if parent is None:
            if t != "log" or self.counts["log"]:
                raise Rejected("unexpected_root")
            self.counts["log"] += 1
        elif t == "trace" and parent == "log":
            self.counts[t] += 1
            if self.counts[t] > CAPS[t]:
                raise Rejected("trace_cap")
            self.trace = {"fields": {}, "keys": set(), "events": 0,
                          "previous": None, "times": set(), "ties": 0, "decreases": 0}
        elif t == "event" and parent == "trace":
            self.counts[t] += 1
            if self.counts[t] > CAPS[t]:
                raise Rejected("event_cap")
            self.record = {"fields": {}, "keys": set()}
        elif t in ("extension", "classifier", "global") and parent == "log":
            self.shape["metadata:" + t] += 1
        elif t == "values" and parent == "list":
            self.shape["nested:values"] += 1
        elif t in TYPES and (parent in ("log", "trace", "event", "global", "values") or parent in TYPES):
            self.counts["attributes"] += 1
            if self.counts["attributes"] > CAPS["attributes"]:
                raise Rejected("attribute_cap")
            self.shape[(parent if parent in ("log", "trace", "event", "global") else "nested") + ":" + t] += 1
            key = attrs.get("key")
            value = attrs.get("value")
            if not key or (value is None and t not in ("list", "container")):
                raise Rejected("malformed_attribute")
            if parent in ("trace", "event"):
                rec = self.trace if parent == "trace" else self.record
                if len(rec["keys"]) >= CAPS["attributes_per_record"]:
                    raise Rejected("record_attribute_cap")
                if key in rec["keys"]:
                    raise Rejected("duplicate_direct_attribute")
                rec["keys"].add(key)
                if key in KNOWN:
                    rec["fields"][key] = (t, value)
        else:
            raise Rejected("unexpected_element_or_parent")
        self.stack.append(t)

    def end(self, name):
        t = tag(name)
        if not self.stack or self.stack.pop() != t:
            raise Rejected("unbalanced_element")
        if t == "event":
            fields = self.record["fields"]
            activity = fields.get("concept:name")
            if activity and activity[0] == "string" and activity[1]:
                self.counts["event_activity_valid"] += 1
                self.activities.add(fingerprint(activity[1]))
                if len(self.activities) > 1000:
                    raise Rejected("activity_cardinality_cap")
            timestamp = fields.get("time:timestamp")
            instant = None
            if timestamp and timestamp[0] == "date" and timestamp[1]:
                try:
                    instant = dt.datetime.fromisoformat(timestamp[1])
                    if instant.tzinfo is None or instant.utcoffset() is None:
                        instant = None
                except ValueError:
                    pass
            if instant is not None:
                self.counts["event_timestamp_valid"] += 1
                if instant in self.trace["times"]:
                    self.trace["ties"] += 1
                self.trace["times"].add(instant)
                prev = self.trace["previous"]
                if prev is not None and instant < prev:
                    self.trace["decreases"] += 1
                self.trace["previous"] = instant
            else:
                self.trace["previous"] = None
            self.trace["events"] += 1
            if self.trace["events"] > 20000:
                raise Rejected("trace_event_cap")
            self.record = {}
        elif t == "trace":
            fields = self.trace["fields"]
            ident = fields.get("concept:name")
            if ident and ident[0] == "string" and ident[1]:
                self.counts["trace_identity_valid"] += 1
                self.trace_ids.add(fingerprint(ident[1]))
            doc = fields.get("Purchasing Document")
            if doc and doc[0] in ("string", "int") and doc[1]:
                self.counts["trace_document_valid"] += 1
                self.documents.add(fingerprint(doc[1]))
            self.counts["empty_traces"] += self.trace["events"] == 0
            self.counts["traces_with_timestamp_ties"] += self.trace["ties"] > 0
            self.counts["repeated_timestamp_events"] += self.trace["ties"]
            self.counts["traces_with_time_decrease"] += self.trace["decreases"] > 0
            self.counts["adjacent_time_decreases"] += self.trace["decreases"]
            self.trace = None

    def text(self, chars):
        if chars.strip():
            raise Rejected("nonwhitespace_text")

    def finish(self):
        if self.stack or self.counts["log"] != 1:
            raise Rejected("incomplete_xml")
        return {"counts": dict(self.counts), "attribute_types": dict(self.shape),
                "trace_distinct": len(self.trace_ids),
                "document_distinct": len(self.documents),
                "activity_distinct": len(self.activities)}


def parse(stream, cap):
    c = Census()
    parser = expat.ParserCreate(namespace_separator="|")
    parser.StartElementHandler = c.start
    parser.EndElementHandler = c.end
    parser.CharacterDataHandler = c.text
    parser.StartDoctypeDeclHandler = refuse
    parser.EntityDeclHandler = refuse
    parser.ExternalEntityRefHandler = refuse
    parser.ProcessingInstructionHandler = refuse
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    total = 0
    sha = hashlib.sha256()
    while block := stream.read(CHUNK):
        total += len(block)
        if total > cap:
            raise Rejected("expanded_cap")
        sha.update(block)
        parser.Parse(block, False)
    parser.Parse(b"", True)
    return c.finish(), {"bytes": total, "sha256": sha.hexdigest()}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def run():
    pin = json.loads(IDENTITY.read_text())
    meta = json.loads(META.read_text())
    r = {"started_at": now(), "gates": [False]*6, "raw_bytes_published": 0,
         "score_rows": 0, "next_event_labels_created": 0, "source": pin["url"]}
    start = time.monotonic()
    try:
        if pin["verdict"] != "ADMIT" or not all(pin["gates"]) or pin["url"] != meta["compressed_url"]:
            raise Rejected("identity_receipt_invalid")
        with tempfile.TemporaryDirectory(prefix="bpi-census-") as td:
            from pathlib import Path
            path = Path(td) / "source.gz"
            request = urllib.request.Request(pin["url"], headers={"Accept-Encoding":"identity",
                                                                "User-Agent":"Research schema census"})
            opener = urllib.request.build_opener(SameHost())
            with opener.open(request, timeout=30) as response:
                final = urlsplit(response.geturl())
                if (response.status != 200 or final.scheme != "https" or
                    final.hostname != urlsplit(pin["url"]).hostname):
                    raise Rejected("source_response")
                with path.open("wb") as file:
                    r["compressed"] = digest(response, 20000000, file)
            r["gates"][0] = r["compressed"] == pin["compressed"]
            if not r["gates"][0]:
                raise Rejected("compressed_identity_mismatch")
            with gzip.open(path, "rb") as f:
                r["expanded"] = digest(f, 730000000)
            r["gates"][1] = r["expanded"] == pin["expanded"]
            if not r["gates"][1]:
                raise Rejected("expanded_identity_mismatch")
            with gzip.open(path, "rb") as f:
                summary, replay = parse(f, 730000000)
            r["gates"][2] = replay == {k: pin["expanded"][k] for k in ("bytes", "sha256")}
            if not r["gates"][2]:
                raise Rejected("parse_identity_mismatch")
            r["census"] = summary
            c = summary["counts"]
            r["gates"][3] = (c.get("trace") == EXPECTED["trace"] and
                             c.get("event") == EXPECTED["event"] and
                             summary["activity_distinct"] == EXPECTED["activity_distinct"])
            r["gates"][4] = (c.get("trace_identity_valid") == c.get("trace") == summary["trace_distinct"] and
                             c.get("event_activity_valid") == c.get("event_timestamp_valid") == c.get("event") and
                             c.get("empty_traces") == 0)
            r["document_grouping_ready"] = (c.get("trace_document_valid") == c.get("trace") and
                                             summary["document_distinct"] == EXPECTED["document_distinct"])
        r["gates"][5] = True  # completed scoped pass, temporary archive deleted; aggregates only
    except (Rejected, expat.ExpatError, OSError, ValueError) as exc:
        r["failure_code"] = str(exc) if isinstance(exc, Rejected) else type(exc).__name__
    r["wall_s"] = time.monotonic() - start
    u = resource.getrusage(resource.RUSAGE_SELF)
    r["cpu_s"] = u.ru_utime + u.ru_stime
    r["peak_rss_kib"] = u.ru_maxrss
    r["completed_at"] = now()
    r["verdict"] = "ADMIT_SHAPE" if all(r["gates"]) and r["cpu_s"] <= 180 else "HOLD"
    OUT.write_text(json.dumps(r, indent=2) + "\n")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (180, 185))
    run()
