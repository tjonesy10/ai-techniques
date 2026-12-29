"""Outcome-blind selected-cohort feature builder.

All values derive from past reference observations. Held-out target columns
are deliberately never loaded. No arbitrary source code is executed.
"""
import argparse
import collections
import gzip
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

import pyarrow.parquet as pq

from x501_preflight import ENV, canonical_question, normalize_text, digest

HEADER = re.compile(r"^Past behavior of routing option ([A-H]) \((\d+) examples\)\s*\n")
REF = re.compile(r"(?:^|\n)Reference example (\d+)\nSubject:\s*([^\n]+)\n")
OUT = re.compile(r"\n\s*Observed outcome\nCorrect answer: (.*?)\nProbability assigned by this model to the correct answer: ([0-9.]+)\nModel's highest-probability answer was correct: (Yes|No)\s*$", re.S)
FEATURES = ("raw_mean", "shrink_mean", "observed_sd", "log_count", "accuracy",
            "subject_shrink", "domain_shrink", "lexical_mean","max_similarity",
            "subject_fraction", "domain_fraction", "minimum")


def wordset(text):
    return set(re.findall(r"\w+", text, flags=re.UNICODE))


def shingles(text):
    tokens = re.findall(r"\w+", text, flags=re.UNICODE)
    return set(zip(tokens, tokens[1:], tokens[2:], tokens[3:])) if len(tokens)>=8 else set()


def jaccard(a,b):
    return len(a&b)/len(a|b) if a and b else 0.0


class NearIndex:
    def __init__(self):
        self.index=collections.defaultdict(set)
        self.data={}
    def add(self,key,stem):
        ss=shingles(stem)
        self.data[key]=ss
        for sig in ss:self.index[sig].add(key)
    def matches(self,stem,threshold=.90):
        ss=shingles(stem)
        c=collections.Counter(k for sig in ss for k in self.index.get(sig,()))
        return {k for k,n in c.items() if n/(len(ss)+len(self.data[k])-n)>=threshold}


def parse_history(text, option_id):
    m=HEADER.match(text)
    if not m or option_id!="MODEL_"+m[1]:
        raise ValueError("candidate_header")
    body=text[m.end():]
    refs=list(REF.finditer(body))
    if len(refs)!=int(m[2]) or [int(n[1]) for n in refs]!=list(range(1,len(refs)+1)):
        raise ValueError("reference_count")
    obs=[]
    for i,n in enumerate(refs):
        b=body[n.end():refs[i+1].start() if i+1<len(refs) else len(body)]
        o=OUT.search(b)
        if not o:raise ValueError("reference_outcome")
        prob=float(o[2])
        if not math.isfinite(prob) or not 0<=prob<=1:raise ValueError("probability")
        stem,full,_=canonical_question(b[:o.start()])
        if not stem:raise ValueError("empty_reference")
        obs.append((normalize_text(n[2]),stem,full,prob,float(o[3]=="Yes")))
    return m[1],obs


def candidate_features(obs,subject,stem):
    if len(obs)<4 or len({r[4] for r in obs})!=2:
        raise ValueError("insufficient_history")
    probabilities=[r[3] for r in obs]
    n=len(obs);mean=statistics.fmean(probabilities)
    ss=[r[3] for r in obs if r[0]==subject]
    domain=subject.split(":",1)[0]
    ds=[r[3] for r in obs if r[0].split(":",1)[0]==domain]
    words=wordset(stem)
    lexical=sorted([(jaccard(words,wordset(r[1])),digest(r[2]),r[3]) for r in obs],
                   reverse=True)[:3]
    sw=sum(x[0] for x in lexical)
    lex=sum(x[0]*x[2] for x in lexical)/sw if sw else mean
    return [mean,(sum(probabilities)+2)/(n+4),statistics.pstdev(probabilities),
            math.log1p(n),statistics.fmean(r[4] for r in obs),
            (sum(ss)+4*mean)/(len(ss)+4),(sum(ds)+4*mean)/(len(ds)+4),
            lex,lexical[0][0],len(ss)/n,len(ds)/n,min(probabilities)]


def load_selected(selection, cohorts, root):
    by_id={r["id"]:(k,r) for k in ("train","tuning","calibration","shifted") for r in cohorts[k]}
    expected=set(by_id);found={}
    for f in selection["shards"]:
        p=root/f["split"]/Path(f["path"]).name
        if p.stat().st_size!=f["bytes"] or hashlib.sha256(p.read_bytes()).hexdigest()!=f["sha256"]:
            raise ValueError("source changed")
        for batch in pq.ParquetFile(p).iter_batches(batch_size=256,columns=["id","env","options"]):
            for row in batch.to_pylist():
                if row["id"] not in expected:continue
                if row["id"] in found:raise ValueError("duplicate id")
                arm,entry=by_id[row["id"]]
                m=ENV.fullmatch(row["env"])
                if not m:raise ValueError("bad env")
                stem,full,_=canonical_question(m[2])
                if digest(stem)!=entry["group"] or digest(full)!=entry["question"] or f["path"]!=entry["path"]:
                    raise ValueError("source group mismatch")
                found[row["id"]]=(arm,entry,stem,row["options"])
    if expected!=set(found):raise ValueError("missing selected row")
    return found


def make_features(records):
    # Conservative cross-role near-duplicate exclusion. Higher priority group
    # wins; hash determines within-group choice, never score or label.
    index=NearIndex()
    valid={}
    drops=collections.Counter()
    priority={"shifted":0,"calibration":1,"tuning":2,"train":3}
    for rid,(arm,entry,stem,options) in sorted(records.items(),key=lambda v:(priority[v[1][0]],v[1][1]["group"])):
        if index.matches(stem):
            drops[arm+":near_duplicate"]+=1;continue
        index.add(entry["group"],stem);valid[rid]=(arm,entry,stem,options)
    # Reference observations matching any selected question are not allowed.
    # Include all groups, even those rejected by near-duplicate admission.
    forbidden={r[1]["group"] for r in records.values()}
    history_index=NearIndex()
    for _,entry,stem,_ in records.values():history_index.add(entry["group"],stem)
    result=[];stripped=collections.Counter()
    for rid,(arm,entry,stem,options) in valid.items():
        try:
            if len(options) not in (2,4,8) or {o["id"] for o in options}!={f"MODEL_{chr(65+i)}" for i in range(len(options))}:
                raise ValueError("candidate_ids")
            candidates=[]
            for o in options:
                _,obs=parse_history(o["text"],o["id"])
                retained=[]
                for record in obs:
                    if digest(record[1]) in forbidden or history_index.matches(record[1]):
                        stripped[arm]+=1
                    else:retained.append(record)
                values=candidate_features(retained,entry["subject"],stem)
                # Semantic identity excludes outer display label and header.
                key=digest(HEADER.sub("",o["text"],count=1))
                candidates.append({"id":o["id"],"semantic":key,"x":values,
                                   "observations":len(retained)})
            if len(set(c["semantic"] for c in candidates))!=len(candidates):
                raise ValueError("duplicate_candidate")
            result.append({"arm":arm,**entry,"candidates":candidates})
        except ValueError as e:
            drops[arm+":"+str(e)]+=1
    return result,dict(drops),dict(stripped)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("selection",type=Path);p.add_argument("cohorts",type=Path)
    p.add_argument("root",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    sel=json.loads(a.selection.read_text());coh=json.loads(gzip.decompress(a.cohorts.read_bytes()))
    rows,drops,stripped=make_features(load_selected(sel,coh,a.root))
    a.output.mkdir(parents=True,exist_ok=True)
    counts=collections.Counter(r["arm"] for r in rows)
    audit={"features":FEATURES,"counts":dict(counts),"drops":drops,"history_refs_stripped":stripped,
           "admitted":counts["train"]>=128 and counts["tuning"]>=64 and counts["calibration"]>=64 and counts["shifted"]>=128}
    (a.output/"features.json.gz").write_bytes(gzip.compress(json.dumps(rows,separators=(",",":")).encode(),mtime=0))
    (a.output/"feature-audit.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(json.dumps(audit,indent=2))
