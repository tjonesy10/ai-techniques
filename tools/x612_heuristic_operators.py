"""Bounded nonce-language operator test; imports only reviewed pinned Cawl rewrite.py."""
import hashlib
import importlib.util
import itertools
import json
import random
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DIGEST = "321515e8eddf58faf439e7a5e0ddc6c7d8860cc651ce7ac3c27ad42a3af48b0b"
WIDE = ("identity", "twice", "thrice", "reverse", "drop")
NARROW = WIDE[:3]
REGIMES = ("identity", "reverse", "unresolved", "rotate")

def bank(op, x):
    if op == "identity": return x
    if op == "twice": return x+x
    if op == "thrice": return x+x+x
    if op == "reverse": return x[::-1]
    if op == "drop": return x[:-1]
    raise ValueError(op)

def oracle(op, x, depth=1):
    result = list(x)
    for _ in range(depth):
        if op == "reverse":
            result.reverse()
        elif op == "rotate":
            result.append(result.pop(0))
        elif op != "identity":
            raise ValueError(op)
    return tuple(result)

def retained(ops, labels):
    return tuple(op for op in ops if all(bank(op, x) == y for x,y in labels))

def active(ops, pool):
    return max(range(len(pool)), key=lambda i: sum(
        bank(a,pool[i]) != bank(b,pool[i]) for a,b in itertools.combinations(ops,2)))

def fixtures():
    rng = random.Random(612)
    for regime in REGIMES:
        for j in range(12):
            tag = f"{regime}_{j}"
            values = []
            for i in range(8):
                a,b,c = (f"{tag}_{i}_{k}" for k in range(3))
                values.append((a,a,a) if i in (0,1) else (a,b,a) if i==2 or (i==3 and regime=="unresolved") else (a,b,c))
            true = ("identity" if j%2==0 else "reverse") if regime=="unresolved" else regime
            yield tag,regime,true,values,rng.randrange(3)

def run(grammar):
    cases = list(fixtures())
    result = {}
    for family,ops in (("cawl",WIDE),("narrow",NARROW),("expanded",WIDE)):
        for policy in ("zero","random","active"):
            start = time.process_time()
            counts = {r:Counter(correct=0,wrong=0,held=0,extra_labels=0) for r in REGIMES}
            for tag,regime,true,v,random_i in cases:
                labels = [(v[0],oracle(true,v[0]))]
                taught = [((f"n{j}",),x) for j,x in enumerate(v)]
                taught.append((("n0","op"),labels[0][1]))
                if policy != "zero":
                    i = random_i if policy=="random" else active(retained(ops,labels),v[1:4])
                    q = i+1
                    labels.append((v[q],oracle(true,v[q])))
                    taught.append(((f"n{q}","op"),labels[-1][1]))
                    counts[regime]["extra_labels"] += 1
                candidates = retained(ops,labels)
                model = grammar(taught) if family=="cawl" else None
                for k in range(4,8):
                    for depth in range(1,4):
                        if model is not None:
                            pred = model.predict((f"n{k}",)+("op",)*depth)
                        else:
                            outs = set()
                            for op in candidates:
                                value = v[k]
                                for _ in range(depth): value = bank(op,value)
                                outs.add(value)
                            pred = next(iter(outs)) if len(outs)==1 else None
                        gold = oracle(true,v[k],depth)
                        key = "held" if pred is None else "correct" if pred==gold else "wrong"
                        counts[regime][key] += 1
            result[f"{family}_{policy}"] = {"regimes":{k:dict(x) for k,x in counts.items()},"cpu_s":time.process_time()-start}
    a,b = (result[f"expanded_{p}"]["regimes"] for p in ("active","random"))
    gates = [sum(a[r]["correct"]-b[r]["correct"] for r in ("identity","reverse"))>=48,
             sum(a[r]["wrong"] for r in ("unresolved","rotate"))==0]
    return {"arms":result,"gates":gates,"fixtures":48,"assessment_per_arm":576}

def main():
    source = Path(sys.argv[1])
    if hashlib.sha256(source.read_bytes()).hexdigest()!=DIGEST:
        raise SystemExit("pinned Cawl file digest mismatch")
    spec = importlib.util.spec_from_file_location("cawl_rewrite",source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = run(module.Grammar)
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__": main()
