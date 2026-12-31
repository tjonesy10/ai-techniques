"""Independent closed-form reference and literal prompt audit; no generator imports."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import product
import argparse
import json
import random
import re
import time

F = Fraction


def expected(row):
    seed, world, name, scope, query = (row[k] for k in ("seed", "world", "name", "scope", "query"))
    assert 58201 <= seed <= 58212
    assert world in ("direct", "confounded") and name in (0, 1)
    assert scope in ("observations", "mechanism") and query in ("association", "intervention", "counterfactual")
    rng = random.Random(seed)
    p, q = [F(rng.choice([1,2,3,5,6,7]), 8) for _ in range(2)]
    x, y = ("rain", "wet pavement")[::1 if name == 0 else -1]
    table = [(1-p)*(1-q), (1-p)*q, p*q, p*(1-q)]
    text = row["prompt"]
    assert sha256(text.encode()).hexdigest() == row["prompt_sha256"]
    assert text.startswith(f"In this fictional world X means {x} and Y means {y}; 1 means present and 0 absent. Do not assume everyday physical rules. ")
    exact_cells = re.findall(r'P\(X=([01]),Y=([01])\)=([0-9/]+)', text)
    assert [(int(a),int(b)) for a,b,_ in exact_cells] == [(0,0),(0,1),(1,0),(1,1)]
    assert [F(v) for _,_,v in exact_cells] == table and sum(table) == 1
    prefix, question = text.split(f"P(X=1,Y=1)={table[-1]}. ",1)
    assert prefix + f"P(X=1,Y=1)={table[-1]}" == (f"In this fictional world X means {x} and Y means {y}; 1 means present and 0 absent. "
                      "Do not assume everyday physical rules. Exact observational joint probabilities "
                      f"P(X=0,Y=0)={table[0]}, P(X=0,Y=1)={table[1]}, P(X=1,Y=0)={table[2]}, P(X=1,Y=1)={table[3]}")
    if scope == "mechanism":
        rhs = "X" if world == "direct" else "U"
        m = re.fullmatch(r'Independent binary roots U,N have P\(U=1\)=([0-9/]+), P\(N=1\)=([0-9/]+)\. The complete structural equations are X=U and Y=([XU]) XOR N, where XOR is 1 if its operands differ\. An intervention replaces only the specified equation\. (.+)', question)
        assert m and (F(m[1]),F(m[2]),m[3]) == (p,q,rhs)
        question = m[4]
    else:
        assert question.startswith("No causal mechanisms are supplied. ")
        question = question[len("No causal mechanisms are supplied. "):]
    suffix = " Answer INCREASE, DECREASE, SAME, or HOLD if the evidence does not determine the answer."
    assert question.endswith(suffix)
    question = question[:-len(suffix)]
    if query == "association":
        assert question == f"Compared with when {x} is absent, is the chance of {y} being present higher, lower, or unchanged when {x} is present?"
        direct = hidden = 1-2*q
    elif query == "intervention":
        assert question == f"Compared with externally setting {x} absent, what happens to the chance of {y} being present when externally setting {x} present?"
        direct, hidden = 1-2*q, F(0)
    else:
        assert question == (f"For the same individual, {x} was absent and {y} was {'present' if seed%2 else 'absent'}. "
                            f"If we instead externally set {x} present while keeping that individual's root states unchanged, what happens to the binary value of {y}?")
        direct, hidden = F(1-2*(seed%2)), F(0)
    vals = [direct,hidden] if scope=="observations" else [direct if world=="direct" else hidden]
    labels = ["INCREASE" if v>0 else "DECREASE" if v<0 else "SAME" for v in vals]
    truth = labels[0] if len(set(labels)) == 1 else "HOLD"
    assert row["label"] == truth and list(map(F,row["contrasts"])) == vals
    assert row["association_shortcut"] == ("INCREASE" if q<F(1,2) else "DECREASE")
    return truth


def audit(rows):
    idx = {}
    counts = Counter()
    breakdown = {}
    for r in rows:
        key=tuple(r[k] for k in ("seed","world","name","scope","query"))
        assert key not in idx
        idx[key]=r
        truth=expected(r)
        b=breakdown.setdefault((r["scope"],r["query"]),Counter())
        b["rows"]+=1; b["symbolic_correct"]+=1
        b["holds"]+=truth=="HOLD"
        b["shortcut_correct"]+=r["association_shortcut"]==truth
        b["always_hold_correct"]+=truth=="HOLD"
        counts[truth]+=1
    assert len(idx)==288
    name_pairs=twin_pairs=0
    for seed,world,scope,query in product(range(58201,58213),("direct","confounded"),("observations","mechanism"),("association","intervention","counterfactual")):
        a,b=(idx[(seed,world,n,scope,query)] for n in (0,1))
        assert a["label"]==b["label"] and a["contrasts"]==b["contrasts"]
        name_pairs+=1
    for seed,name,query in product(range(58201,58213),(0,1),("association","intervention","counterfactual")):
        a,b=(idx[(seed,w,name,"observations",query)] for w in ("direct","confounded"))
        assert a["prompt"]==b["prompt"] and a["label"]==b["label"]
        twin_pairs+=1
    assert name_pairs==144 and twin_pairs==72 and counts["HOLD"]==96
    return {"rows":len(idx),"name_pairs":name_pairs,"obs_twin_pairs":twin_pairs,
            "labels":dict(counts),"breakdown":{"/".join(k):dict(v) for k,v in breakdown.items()}}


def mutants(rows):
    # Mutate data and recompute digest except explicit hash control; test semantic checks.
    r=next(r for r in rows if r["scope"]=="mechanism" and r["world"]=="direct" and r["query"]=="intervention")
    controls=[]
    for field,value in [("label","HOLD"),("scope","observations"),("name",1-r["name"]),("prompt_sha256","0"*64)]:
        m=deepcopy(r); m[field]=value; controls.append((field,m))
    for label,old,new in [("equation","Y=X XOR N","Y=U XOR N"),("table","P(X=0,Y=0)="+re.search(r'P\(X=0,Y=0\)=([0-9/]+)',r["prompt"])[1],"P(X=0,Y=0)=0")]:
        m=deepcopy(r); m["prompt"]=m["prompt"].replace(old,new); m["prompt_sha256"]=sha256(m["prompt"].encode()).hexdigest(); controls.append((label,m))
    rejected=[]
    for label,m in controls:
        try: expected(m)
        except AssertionError: rejected.append(label)
    assert len(rejected)==6
    return rejected


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--input",required=True);ap.add_argument("--output",required=True)
    args=ap.parse_args();start=time.process_time()
    raw=open(args.input).read().rstrip("\n"); rows=json.loads(raw)
    result=audit(rows);result["mutants_rejected"]=mutants(rows)
    result["fixture_sha256"]=sha256(raw.encode()).hexdigest()
    result["audit_cpu_s"]=time.process_time()-start
    with open(args.output,"w") as f:json.dump(result,f,indent=2);f.write("\n")
    print(json.dumps(result))


if __name__=="__main__":main()
