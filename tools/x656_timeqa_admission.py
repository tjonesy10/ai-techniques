"""Source-only qualification of publisher TimeQA human paraphrases."""
import argparse
import hashlib
import json
import re
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

REV = "38b05989070c1168b2bef3d5a2656afeeba763dc"
SOURCES = {
    "easy": (26871461,"03f1f430d6cdd95e6aead32ce4aef2bab08ebcd5"),
    "hard": (26871056,"e26e2388309719fe7c638194309aa7690a005f27"),
}
URL = f"https://raw.githubusercontent.com/wenhuchen/Time-Sensitive-QA/{REV}/dataset"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def verify(raw, size, blob):
    return len(raw) == size and hashlib.sha1(b"blob "+str(size).encode()+b"\0"+raw).hexdigest() == blob

def strict_object(pairs):
    d = {}
    for key, value in pairs:
        if key in d:
            raise ValueError("duplicate JSON key")
        d[key] = value
    return d

def normalize(s):
    return " ".join(s.casefold().split())

def project(rows):
    if type(rows) is not list or not rows:
        raise ValueError("nonempty array required")
    ids, records = set(), []
    for row in rows:
        if type(row) is not dict or not {"idx","context","question"} <= row.keys():
            raise ValueError("missing input fields")
        idx, context, question = (row[k] for k in ("idx","context","question"))
        if type(idx) not in (str,int) or not str(idx).strip() or idx in ids:
            raise ValueError("invalid or repeated idx")
        if any(type(s) is not str or not s.strip() for s in (context,question)):
            raise ValueError("invalid input text")
        ids.add(idx)
        records.append((sha(str(idx).encode()), sha(normalize(context).encode()), sha(normalize(question).encode()), len(context.split()), len(question.split()), bool(re.search(r"\b[12][0-9]{3}\b", question))))
    return records

def census(projections):
    docs, pairs = defaultdict(set), defaultdict(set)
    out = {}
    for mode, rows in projections.items():
        docs[mode] = {r[1] for r in rows}
        pairs[mode] = {(r[1],r[2]) for r in rows}
        out[mode] = {"rows":len(rows),"documents":len(docs[mode]),"unique_document_question_pairs":len(pairs[mode]),
            "year_literal_questions":sum(r[5] for r in rows),"max_context_words":max(r[3] for r in rows),
            "max_question_words":max(r[4] for r in rows),"projection_sha256":sha(json.dumps(sorted(rows),separators=(",",":")).encode())}
    union = docs["easy"] | docs["hard"]
    split = {d: int(d[:8],16)%2 for d in union}
    groups = [{d for d in union if split[d]==i} for i in range(2)]
    cohort = [{m:sum(split[r[1]]==i for r in rows) for m,rows in projections.items()} for i in range(2)]
    out["overlap"]={"documents":len(docs["easy"] & docs["hard"]),"document_question_pairs":len(pairs["easy"] & pairs["hard"])}
    out["cohorts"]=[{"documents":len(g),"rows":c,"membership_sha256":sha("\n".join(sorted(g)).encode())} for g,c in zip(groups,cohort)]
    out["disjoint"]=not bool(groups[0]&groups[1]) and groups[0]|groups[1]==union
    return out

def run(directory):
    proj, identities = {}, {}
    for mode,(size,blob) in SOURCES.items():
        raw=(directory/f"{mode}.json").read_bytes()
        if not verify(raw,size,blob):
            raise ValueError("source identity failed")
        identities[mode]={"bytes":len(raw),"git_blob":blob,"sha256":sha(raw)}
        proj[mode]=project(json.loads(raw,object_pairs_hook=strict_object))
    report=census(proj)
    report["sources"]=identities
    report["gates"]=[True, True, True, report["disjoint"], all(g["documents"]>=12 and min(g["rows"].values())>=12 for g in report["cohorts"])]
    return report

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("--fetch",action="store_true")
    a=p.parse_args()
    if a.fetch:
        a.directory.mkdir(parents=True,exist_ok=True)
        for mode,(size,blob) in SOURCES.items():
            with urllib.request.urlopen(f"{URL}/human_test.{mode}.json",timeout=60) as response:
                raw=response.read(size+1)
            if not verify(raw,size,blob):
                raise ValueError("download identity failed")
            (a.directory/f"{mode}.json").write_bytes(raw)
    print(json.dumps(run(a.directory),sort_keys=True,indent=2))
