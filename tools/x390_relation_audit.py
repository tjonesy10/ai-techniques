"""Independent coordinate replay and exact answer/binding recount."""
import collections
import copy
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path


def norm(s):
    return " ".join(re.findall(r"\w+",s.casefold()))


def audit(kbpath,trainpath,report,out):
    t=time.process_time()
    kb=json.loads(Path(kbpath).read_text())
    rows=json.loads(Path(trainpath).read_text())
    E,C=kb["entities"],kb["concepts"]
    ix=collections.defaultdict(list)
    for cid,c in C.items():
        ix[c["name"]].append(cid)
    def belongs(obj,concept):
        if obj not in E: return False
        queue=list(E[obj]["instanceOf"]); seen=set()
        while queue:
            cid=queue.pop(0)
            if cid in seen: continue
            if cid in ix[concept]: return True
            seen.add(cid); queue.extend(C.get(cid,{}).get("instanceOf",[]))
        return False
    def source(eid,key):
        if eid not in E or len(key)!=3: return []
        pred,direction,concept=key
        return [(j,r["object"]) for j,r in enumerate(E[eid]["relations"])
                if r["predicate"]==pred and r["direction"]==direction and belongs(r["object"],concept)]
    def valid(p):
        if p is None: return True
        v=source(p["entity"],p["key"])
        return bool(v) and p["positions"]==[j for j,_ in v] and p["objects"]==sorted({obj for j,obj in v}) and {E[obj]["name"] for j,obj in v}=={p["answer"]}
    prev=set(random.Random(388).sample(range(len(rows)),12000))
    cohorts=[[],[],[]]; names=[set(),set(),set()]
    for i,r in enumerate(rows):
        if i in prev or [p["function"] for p in r["program"]]!=["Find","Relate","FilterConcept","What"]: continue
        name=norm(r["program"][0]["inputs"][0])
        g=int(hashlib.sha256(name.encode()).hexdigest(),16)%10
        arm=0 if g<6 else 1 if g<8 else 2
        cohorts[arm].append(i);names[arm].add(name)
    assert not (names[0]&names[1] or names[0]&names[2] or names[1]&names[2])
    R=json.loads(Path(report).read_text())
    assert list(map(len,cohorts))==R["split_counts"]
    assert [r["row"] for r in R["receipts"]]==cohorts[2]
    counts={k:collections.Counter() for k in ("lexical","global","local","selective")}
    totals=collections.Counter(); errs=[]; hashes=[]; sample=None
    for r in R["receipts"]:
        i=r["row"]; row=rows[i]; p=row["program"]; name=norm(p[0]["inputs"][0])
        key=p[1]["inputs"]+p[2]["inputs"]
        eid=r["anchor"]
        anchor_good=eid in E and norm(E[eid]["name"])==name
        totals["anchor_correct"]+=anchor_good
        totals["gold_source_unique_at_anchor"]+=bool(anchor_good and {E[obj]["name"] for _,obj in source(eid,key)}=={row["answer"]})
        d={"row":i}
        for arm,c in counts.items():
            pkt=r[arm]; c["queries"]+=1;c["bytes"]+=len(json.dumps(pkt,separators=(",",":"),ensure_ascii=False).encode())
            if not valid(pkt) or (pkt is not None and pkt["entity"]!=eid): errs.append([i,arm])
            binding=bool(pkt and anchor_good and pkt["key"]==key)
            answer=bool(pkt and pkt["answer"]==row["answer"])
            both=binding and answer
            c["binding_exact"]+=binding;c["answer_exact"]+=answer;c["both_exact"]+=both
            c["proposals"]+=pkt is not None;c["wrong_nonnull"]+=pkt is not None and not both
            if pkt: sample=pkt
            d[arm+"_exact"]=both
            d[arm+"_sha256"]=hashlib.sha256(json.dumps(pkt,sort_keys=True).encode()).hexdigest()
        hashes.append(d)
    assert sample
    corrupt={"wrong_answer":not valid(dict(sample,answer=sample["answer"]+"|BAD")),
             "wrong_position":not valid(dict(sample,positions=[99999999])),
             "wrong_object":not valid(dict(sample,objects=["BAD"])),
             "wrong_direction":not valid(dict(sample,key=[sample["key"][0],"BAD",sample["key"][2]]))}
    l,g,a,s=(counts[k] for k in ("lexical","global","local","selective")); n=len(cohorts[2])
    gates={"gain_vs_lexical":s["both_exact"]-l["both_exact"]>=.05*n,
           "absolute":s["both_exact"]>=.60*n,
           "wrong_vs_lexical":s["wrong_nonnull"]<=l["wrong_nonnull"],
           "wrong_vs_local":s["wrong_nonnull"]<a["wrong_nonnull"],
           "cpu_per_exact":s["both_exact"]>0 and R["cpu"]["selective"]*l["both_exact"]<=2*R["cpu"]["lexical"]*s["both_exact"],
           "integrity":not errs and all(corrupt.values())}
    result={"counts":counts,"totals":totals,"group_counts":list(map(len,names)),"corruptions":corrupt,"errors":errs,"gates":gates,"audit_cpu":time.process_time()-t,"digests":hashes}
    Path(out).write_text(json.dumps(result,sort_keys=True))
    print({k:v for k,v in result.items() if k!="digests"})


if __name__=="__main__":
    audit(*sys.argv[1:])
