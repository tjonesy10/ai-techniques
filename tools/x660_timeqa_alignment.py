"""Compare a frozen blind manifest to the publisher, without retuning."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from tools.x656_timeqa_admission import SOURCES, verify, sha, normalize, project
from tools.x657_timeqa_jsonl import parse_lines
from tools.x659_timeqa_blind import extract

def offsets(row, targets):
    if "from" not in row:
        return ["missing"] * len(targets)
    starts = row["from"]
    if type(starts) is not list or len(starts)!=len(targets):
        return ["malformed"] * len(targets)
    ctx = row["context"]
    return ["malformed" if type(i) is not int or i<0 or i+len(t)>len(ctx)
            else "exact" if ctx[i:i+len(t)]==t else "mismatch"
            for t,i in zip(targets,starts)]

def compare(panel, blind, rows):
    selected=extract(panel,rows)
    if len(blind)!=len(selected):
        raise ValueError("manifest length")
    result=[]
    for s,b in zip(selected,blind):
        identity=(s["mode"],s["id_sha256"])
        if identity!=(b["mode"],b["id_sha256"]):
            raise ValueError("manifest order")
        sentences=re.split(r"(?<=[.!?])\s+",s["context"])
        indices=b["sentence_indices"]
        if (b["support_line"]!=1 or len(s["context"].splitlines())!=1 or
            not indices or any(type(i) is not int or not 1<=i<=len(sentences) for i in indices) or
            [sha(sentences[i-1].encode()) for i in indices]!=b["support_sentence_sha256"]):
            raise ValueError("support binding")
        r=next(r for r in rows[s["mode"]] if sha(str(r["idx"]).encode())==s["id_sha256"])
        targets=r.get("targets")
        if type(targets) is not list or not targets or any(type(t) is not str or not normalize(t) for t in targets):
            raise ValueError("invalid target shape")
        t={sha(normalize(t).encode()) for t in targets}
        c=set(b["candidate_sha256"])
        if b["decision"] not in ("candidate","hold") or (b["decision"]=="candidate")!=bool(c):
            raise ValueError("invalid decision")
        classification="hold" if not c else "aligned" if c==t else "mismatch"
        result.append({"mode":identity[0],"id_sha256":identity[1],"classification":classification,
                       "target_hashes":sorted(t),"candidate_hashes":sorted(c),"intersection":len(c&t),
                       "offsets":offsets(r,targets),"support_verified":True})
    return {"rows":result,"classes":dict(Counter(r["classification"] for r in result)),
            "offsets":dict(Counter(o for r in result for o in r["offsets"]))}

def run(directory,panel,blind):
    rows={}
    for mode,(size,blob) in SOURCES.items():
        raw=(directory/f"{mode}.json").read_bytes()
        if not verify(raw,size,blob):
            raise ValueError("source identity")
        rows[mode]=parse_lines(raw)
        project(rows[mode])
    return compare(panel,blind,rows)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.directory,json.loads(Path("runs/X658-dev-001/panel.json").read_text()),
          json.loads(Path("runs/X659-dev-001/blind-decisions.json").read_text())),sort_keys=True,indent=2))
