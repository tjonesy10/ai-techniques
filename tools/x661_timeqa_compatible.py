"""Explicitly hold malformed labels instead of dropping rows."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from tools.x656_timeqa_admission import SOURCES, verify, sha, normalize, project
from tools.x657_timeqa_jsonl import parse_lines
from tools.x659_timeqa_blind import extract
from tools.x660_timeqa_alignment import compare

def shape(row):
    if "targets" not in row: return "missing"
    t=row["targets"]
    if type(t) is not list: return "not-list"
    if not t: return "empty-list"
    if any(type(x) is not str for x in t): return "non-string-member"
    if any(not normalize(x) for x in t): return "empty-normalized-member"
    return "compatible"

def audit(panel,blind,rows):
    selected=extract(panel,rows)
    if len(blind)!=len(selected): raise ValueError("manifest length")
    result=[]
    for p,s,b in zip(panel["rows"],selected,blind):
        if (s["mode"],s["id_sha256"])!=(b["mode"],b["id_sha256"]):
            raise ValueError("manifest order")
        sentences=re.split(r"(?<=[.!?])\s+",s["context"])
        idx=b["sentence_indices"]
        if (b["support_line"]!=1 or len(s["context"].splitlines())!=1 or not idx or
            any(type(i) is not int or not 1<=i<=len(sentences) for i in idx) or
            [sha(sentences[i-1].encode()) for i in idx]!=b["support_sentence_sha256"]):
            raise ValueError("support binding")
        r=next(r for r in rows[s["mode"]] if sha(str(r["idx"]).encode())==s["id_sha256"])
        kind=shape(r)
        if kind=="compatible":
            entry=compare({"rows":[p]},[b],{s["mode"]:[r]})["rows"][0]
        else:
            entry={"mode":s["mode"],"id_sha256":s["id_sha256"],"classification":"incompatible-hold","offsets":[],"support_verified":True}
        entry.update(target_shape=kind,blind_decision=b["decision"])
        result.append(entry)
    return {"rows":result,"shapes":dict(Counter(r["target_shape"] for r in result)),
            "classes":dict(Counter(r["classification"] for r in result)),
            "offsets":dict(Counter(o for r in result for o in r["offsets"]))}

def run(directory,panel,blind):
    rows={}
    for mode,(size,blob) in SOURCES.items():
        raw=(directory/f"{mode}.json").read_bytes()
        if not verify(raw,size,blob): raise ValueError("source identity")
        rows[mode]=parse_lines(raw)
        project(rows[mode])
    return audit(panel,blind,rows)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.directory,json.loads(Path("runs/X658-dev-001/panel.json").read_text()),
          json.loads(Path("runs/X659-dev-001/blind-decisions.json").read_text())),sort_keys=True,indent=2))
