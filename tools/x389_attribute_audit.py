"""Verify source coordinates and answer independently; only inert local data."""
import collections
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path


def normalized(s):
    return " ".join(re.findall(r"\w+",s.casefold()))


def render(v):
    kind=v["type"]; z=v["value"]
    if kind=="date":
        y,m,d=map(int,z.split("/"))
        # Preserve the source format with zero-padded calendar fields.
        return f"{y:04d}-{m:02d}-{d:02d}"
    if kind=="quantity":
        whole=int(z)
        sval=str(whole) if z-whole<.00001 else str(z)
        return sval if v["unit"]=="1" else sval+" "+v["unit"]
    if kind=="year" or kind=="string":
        return str(z)
    raise ValueError(kind)


def valid(p,entities):
    if p is None:
        return True
    e=entities.get(p.get("entity"))
    if not e:
        return False
    values=[]
    for j,a in enumerate(e["attributes"]):
        if a["key"]!=p["key"]:
            continue
        try:
            values.append((j,render(a["value"])))
        except (ValueError,KeyError,OverflowError):
            continue
    return bool(values) and [j for j,_ in values]==p["positions"] and {v for _,v in values}=={p["answer"]}


def audit(kbfile,trainfile,valfile,report,out):
    t=time.process_time()
    ents=json.loads(Path(kbfile).read_text())["entities"]
    val=json.loads(Path(valfile).read_text())
    prev=set(random.Random(1388).sample(range(len(val)),1000))
    expected=[i for i,r in enumerate(val) if i not in prev and tuple(x["function"] for x in r["program"])==("Find","QueryAttr")]
    r=json.loads(Path(report).read_text())
    assert [x["row"] for x in r["receipts"]]==expected
    counts={k:collections.Counter() for k in ("lexical","global","local")}
    totals=collections.Counter()
    names=collections.defaultdict(list)
    for eid,e in ents.items():
        names[normalized(e["name"])].append(eid)
    heldout_names={normalized(val[i]["program"][0]["inputs"][0]) for i in expected}
    train=json.loads(Path(trainfile).read_text())
    training_names=set()
    train_n=0
    for row in train:
        if tuple(x["function"] for x in row["program"])!=("Find","QueryAttr"):
            continue
        name=normalized(row["program"][0]["inputs"][0])
        if name in heldout_names:
            continue
        # Independent padded token subsequence, not candidate masker.
        if " "+name+" " in " "+normalized(row["question"])+" ":
            training_names.add(name);train_n+=1
    assert train_n==r["train_examples"] and not training_names&heldout_names
    errors=[]
    digests=[]
    sample=None
    for rec in r["receipts"]:
        i=rec["row"]
        row=val[i]
        name,key=row["program"][0]["inputs"][0],row["program"][1]["inputs"][0]
        true_ids=names[normalized(name)]
        totals["queries"]+=1
        totals["anchor_correct"]+=rec["anchor"] in true_ids
        totals["gold_unique_entity"]+=len(true_ids)==1
        authoritative=set()
        for eid in true_ids:
            for a in ents[eid]["attributes"]:
                if a["key"]==key:
                    try: authoritative.add(render(a["value"]))
                    except (ValueError,KeyError,OverflowError): pass
        totals["gold_single_answer"]+=authoritative=={row["answer"]}
        dig={"row":i,"anchor_correct":rec["anchor"] in true_ids}
        for arm,c in counts.items():
            p=rec[arm]
            c["queries"]+=1
            c["bytes"]+=len(json.dumps(p,separators=(",",":"),ensure_ascii=False).encode())
            good=valid(p,ents)
            if not good:
                errors.append([i,arm])
            if p:
                sample=p
                if p["entity"]!=rec["anchor"]:
                    errors.append([i,arm,"anchor_mismatch"])
                c["proposals"]+=1
            bind=bool(p and p["entity"] in true_ids and p["key"]==key)
            answer=bool(p and p["answer"]==row["answer"])
            both=bind and answer
            c["binding_exact"]+=bind
            c["answer_exact"]+=answer
            c["both_exact"]+=both
            c["wrong_nonnull"]+=bool(p) and not both
            dig[arm+"_exact"]=both
            dig[arm+"_sha256"]=hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
        digests.append(dig)
    assert sample
    corruptions={"wrong_value":not valid(dict(sample,answer=sample["answer"]+"|BAD"),ents),
                 "wrong_id":not valid(dict(sample,entity="BAD"),ents),"wrong_coordinate":not valid(dict(sample,positions=[99999999]),ents)}
    l,g,a=counts["lexical"],counts["global"],counts["local"]
    n=len(expected)
    gates={"local_vs_lexical":a["both_exact"]-l["both_exact"]>=.10*n,
           "local_vs_global":a["both_exact"]-g["both_exact"]>=.05*n,
           "absolute":a["both_exact"]>=.65*n,
           "wrong_vs_global":a["wrong_nonnull"]<=g["wrong_nonnull"],
           "cpu_per_exact":a["both_exact"]>0 and r["cpu"]["local"]*g["both_exact"]<=1.25*r["cpu"]["global"]*a["both_exact"],
           "integrity":not errors and all(corruptions.values())}
    result={"counts":counts,"totals":totals,"gates":gates,"errors":errors,"corruptions":corruptions,"audit_cpu":time.process_time()-t,"digests":digests}
    Path(out).write_text(json.dumps(result,sort_keys=True))
    print({k:v for k,v in result.items() if k!="digests"})


if __name__=="__main__":
    audit(*sys.argv[1:])
