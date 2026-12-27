"""Independent audit of projected KoPL graph topology; never executes a dataset program."""
from collections import Counter
import hashlib
import json
import random
import sys
import time
from pathlib import Path


def typed(program):
    return [json.dumps((p["function"],len(p["inputs"]),tuple(i-j for j in p["dependencies"])),separators=(",",":")) for i,p in enumerate(program)]


def valid(seq,vocab):
    if seq is None or len(seq)==0:
        return False
    used=set()
    for i,token in enumerate(seq):
        if token not in vocab:
            return False
        op,arity,relative=json.loads(token)
        absolute=[i-d for d in relative]
        if len(set(absolute))!=len(absolute) or any(j<0 or j>=i for j in absolute):
            return False
        used.update(absolute)
    return used==set(range(len(seq)-1))


def audit(trainpath,testpath,report,out):
    start=time.process_time()
    train=json.loads(Path(trainpath).read_text())
    test=json.loads(Path(testpath).read_text())
    selected=set(random.Random(388).sample(range(len(train)),12000))
    expected=set(random.Random(1388).sample(range(len(test)),1000))
    questions={train[i]["question"] for i in selected}
    expected=sorted(i for i in expected if test[i]["question"] not in questions)
    seqs={tuple(typed(train[i]["program"])) for i in selected}
    vocab={t for s in seqs for t in s}
    r=json.loads(Path(report).read_text())
    assert [p["row"] for p in r["receipts"]]==expected
    counts={arm:Counter() for arm in ("nearest","greedy","beam")}
    bags=Counter()
    errors=[]
    digests=[]
    for p in r["receipts"]:
        row=p["row"]
        target=typed(test[row]["program"])
        unseen=tuple(target) not in seqs
        if p["neighbor"] not in selected or typed(train[p["neighbor"]]["program"])!=p["nearest"]:
            errors.append(("wrong_neighbor",row))
        bag=p["predicted_bag"]
        if not set(bag)<=vocab or any(type(v)!=int or v<1 for v in bag.values()):
            errors.append(("invalid_bag",row))
        bags["factor_exact"]+=bag==Counter(target)
        bags["nearest_exact"]+=Counter(p["nearest"])==Counter(target)
        bags["factor_overlap"]+=sum((Counter(bag)&Counter(target)).values())
        bags["nearest_overlap"]+=sum((Counter(p["nearest"])&Counter(target)).values())
        bags["factor_atoms"]+=sum(bag.values())
        bags["nearest_atoms"]+=len(p["nearest"])
        bags["gold_atoms"]+=len(target)
        d={"row":row,"unseen_gold":unseen}
        for arm,c in counts.items():
            seq=p[arm]
            ok=valid(seq,vocab)
            exact=seq==target
            c["queries"]+=1
            c["proposals"]+=seq is not None
            c["valid"]+=ok
            c["exact"]+=exact
            c["valid_wrong"]+=ok and not exact
            c["unseen"]+=unseen
            c["unseen_exact"]+=unseen and exact
            c["bytes"]+=len(json.dumps(seq,separators=(",",":")).encode())
            d[arm+"_exact"]=exact
            d[arm+"_valid"]=ok
            d[arm+"_digest"]=hashlib.sha256(json.dumps(seq,sort_keys=True).encode()).hexdigest()
            if arm!="nearest" and seq is not None and Counter(seq)!=bag:
                errors.append(("bag_mismatch",row,arm))
            if arm in ("nearest","beam") and seq is not None and not ok:
                errors.append(("invalid_graph",row,arm))
        digests.append(d)
    first=next(p["nearest"] for p in r["receipts"] if len(p["nearest"])>=2)
    invalid_offset=next(t for t in vocab if json.loads(t)[2])
    corruptions={"future_dependency":not valid([invalid_offset,*first],vocab),"unknown_operation":not valid(first+["unknown"],vocab),"disconnected_graph":not valid(first+[next(t for t in vocab if not json.loads(t)[2])],vocab)}
    a,b,c=counts["nearest"],counts["greedy"],counts["beam"]
    gates={"bag_gain":bags["factor_exact"]-bags["nearest_exact"]>=.05*len(expected),
           "beam_gain":c["exact"]-a["exact"]>=.03*len(expected),
           "unseen_gain":c["unseen_exact"]>=5,
           "validity_gain":c["valid"]>=b["valid"] and c["exact"]>=b["exact"],
           "cost_per_correct":c["exact"]>0 and r["cpu"]["beam"]*a["exact"]<=r["cpu"]["nearest"]*c["exact"],
           "integrity":not errors and all(corruptions.values())}
    result={"counts":counts,"bags":bags,"gates":gates,"errors":errors,"corruptions":corruptions,"audit_cpu":time.process_time()-start,"digests":digests}
    Path(out).write_text(json.dumps(result,sort_keys=True))
    print({k:v for k,v in result.items() if k!="digests"})


if __name__=="__main__":
    audit(*sys.argv[1:])
