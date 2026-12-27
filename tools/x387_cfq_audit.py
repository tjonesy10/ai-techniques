"""Independent evaluator for projected CFQ query signatures."""
import collections
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq


def gold(q):
    head, body = q.split("{",1)
    clauses = body.rsplit("}",1)[0].strip().splitlines()
    c = collections.Counter()
    c["@count" if re.search(r"SELECT count\(\*\)", head) else "@select"] = 1
    for line in clauses:
        if re.match(r"\s*FILTER\s*\(", line):
            c["@filter"] += 1
            continue
        m = re.fullmatch(r"\s*\S+\s+(\S+)\s+(\S+?)(?:\s+\.)?\s*", line)
        if not m:
            raise ValueError(line)
        pred, obj = m.groups()
        c[f"a:{obj}" if pred=="a" else pred] += 1
    return c


def key(bag):
    return tuple(sorted(bag.items()))


def audit(train, test, inputfile, output):
    t = time.process_time()
    tr = pq.read_table(train).to_pylist()
    te = pq.read_table(test).to_pylist()
    r = json.loads(Path(inputfile).read_text())
    train_idx = set(random.Random(387).sample(range(len(tr)),12000))
    test_idx = set(random.Random(1387).sample(range(len(te)),1000))
    prompts = {tr[i]["question"] for i in train_idx}
    expected = sorted(i for i in test_idx if te[i]["question"] not in prompts)
    assert [p["row"] for p in r["receipts"]] == expected
    training = {key(gold(tr[i]["query"])) for i in train_idx}
    vocab = {k for b in training for k,_ in b}
    result = {arm:collections.Counter() for arm in ("nearest","factorized")}
    digests = []
    errors = []
    def valid(p):
        return set(p).issubset(vocab) and all(type(v) is int and v>0 for v in p.values())
    for rec in r["receipts"]:
        row = rec["row"]
        label = gold(te[row]["query"])
        unseen = key(label) not in training
        if rec["neighbor"] not in train_idx or gold(tr[rec["neighbor"]]["query"]) != rec["nearest"]:
            errors.append(row)
        d={"row":row,"unseen_signature":unseen}
        for arm in result:
            counts = result[arm]
            pred = rec[arm]
            if not valid(pred):
                errors.append(row)
            exact = pred == label
            counts["total"] += 1
            counts["exact"] += exact
            counts["unseen"] += unseen
            counts["unseen_exact"] += exact and unseen
            counts["matched_atoms"] += sum((collections.Counter(pred) & label).values())
            counts["predicted_atoms"] += sum(pred.values())
            counts["gold_atoms"] += sum(label.values())
            counts["bytes"] += len(json.dumps(pred,sort_keys=True,separators=(",",":")).encode())
            d[arm+"_exact"] = exact
            d[arm+"_sha256"] = hashlib.sha256(json.dumps(pred,sort_keys=True).encode()).hexdigest()
        digests.append(d)
    first = r["receipts"][0]["nearest"]
    bad = dict(first)
    bad["@invented"] = 1
    bad2 = dict(first)
    bad2[next(iter(bad2))] = -1
    bad3 = dict(first)
    bad3[next(iter(bad3))] += 1
    corruptions = {"unknown_atom":not valid(bad),"negative_count":not valid(bad2),"altered_neighbor":bad3 != gold(tr[r["receipts"][0]["neighbor"]]["query"])}
    a,b=result["nearest"],result["factorized"]
    gates={"exact_gain":b["exact"]-a["exact"]>=0.05*len(expected),
           "unseen_exact":b["unseen"]>0 and b["unseen_exact"]>=0.1*b["unseen"],
           "recall":b["matched_atoms"]>=a["matched_atoms"],
           "precision":b["matched_atoms"]*a["predicted_atoms"]>=a["matched_atoms"]*b["predicted_atoms"],
           "cpu":r["cpu"]["factorized"]<=3*r["cpu"]["nearest"],
           "integrity":not errors and all(corruptions.values())}
    out={"counts":result,"gates":gates,"corruptions":corruptions,"errors":errors,
         "audit_cpu":time.process_time()-t,"digests":digests}
    Path(output).write_text(json.dumps(out,sort_keys=True))
    print({k:v for k,v in out.items() if k!="digests"})


if __name__=="__main__":
    audit(*sys.argv[1:])
