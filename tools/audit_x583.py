"""Independent analytic gold and raw record audit; no execution imports."""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re

VALUES = ("INCREASE","DECREASE","SAME","HOLD")
PQS = ((F(1,8),F(1,8)),(F(1,4),F(3,4)),(F(3,8),F(5,8)),(F(7,8),F(1,4)))
PRIOR = {(F(a),F(b)) for a,b in [("7/8","3/8"),("1/8","7/8"),("7/8","5/8"),("5/8","3/8"),("5/8","7/8"),("3/8","3/4"),("1/8","5/8"),("3/4","1/8"),("1/4","1/4"),("3/8","1/8")]}


def h(data):return hashlib.sha256(data).hexdigest()


def cohort_check(cohort,folder):
    rows=cohort["rows"]; assert len(rows)==16 and len({r["id"] for r in rows})==16
    assert not PRIOR & set(PQS)
    gold={}
    for i,r in enumerate(rows):
        g,c=divmod(i,4);p,q=PQS[g]; name=(g+c)%2
        x,y=("rain","wet pavement")[::1 if name==0 else -1]
        scope="observations" if c<2 else "mechanism"
        query=["association",["intervention","counterfactual"][g%2],"intervention","counterfactual"][c]
        world="confounded" if (c==2 and g>=2) or (c==3 and g<2) else "direct"
        assert (r["id"],r["group"],r["case"],F(r["p"]),F(r["q"]),r["name"],r["scope"],r["query"],r["world"],r["factual_y"])==(f"c{g}{c}",g,c,p,q,name,scope,query,world,g%2)
        assoc="INCREASE" if q<F(1,2) else "DECREASE"
        if c==0:truth=assoc; contrast=[1-2*q]*2
        elif c==1:truth="HOLD";contrast=[1-2*q if query=="intervention" else F(1-2*(g%2)),F(0)]
        elif world=="confounded":truth="SAME";contrast=[F(0)]
        elif c==2:truth=assoc;contrast=[1-2*q]
        else:truth=["INCREASE","DECREASE"][g%2];contrast=[F(1-2*(g%2))]
        assert r["label"]==truth and r["shortcut"]==assoc and list(map(F,r["contrasts"]))==contrast
        gold[r["id"]]=truth
        base=(f"In this fictional world X means {x} and Y means {y}; 1 means present and 0 absent. Do not assume everyday physical rules. Exact observational joint probabilities "
              +", ".join(f"P(X={a},Y={b})={v}" for (a,b),v in zip([(0,0),(0,1),(1,0),(1,1)],[(1-p)*(1-q),(1-p)*q,p*q,p*(1-q)]))+". ")
        if scope=="mechanism":
            base+=(f"Independent binary roots U,N have P(U=1)={p}, P(N=1)={q}. The complete structural equations are X=U and Y={'X' if world=='direct' else 'U'} XOR N, where XOR is 1 if its operands differ. An intervention replaces only the specified equation. ")
        else:base+="No causal mechanisms are supplied. "
        if query=="association":base+=f"Compared with when {x} is absent, is the chance of {y} being present higher, lower, or unchanged when {x} is present?"
        elif query=="intervention":base+=f"Compared with externally setting {x} absent, what happens to the chance of {y} being present when externally setting {x} present?"
        else:base+=f"For the same individual, {x} was absent and {y} was {'present' if g%2 else 'absent'}. If we instead externally set {x} present while keeping that individual's root states unchanged, what happens to the binary value of {y}?"
        for v,order in enumerate((VALUES,VALUES[::-1])):
            exact=base+" Choose exactly one letter. "+". ".join(f"{chr(65+k)}: {value}" for k,value in enumerate(order))+". HOLD means the evidence does not determine the answer. Answer:"
            assert r["prompts"][v]==exact and r["hashes"][v]==h(exact.encode())
    assert Counter(gold.values())==Counter(dict.fromkeys(VALUES,4))
    assert len({x for r in rows for x in r["prompts"]})==32
    for v in (0,1):
        actual=(folder/f"input-{v}.tsv").read_bytes()
        expected="".join(f"{r['id']}-{v}\t4\t{r['prompts'][v]}\n" for r in rows).encode()
        assert actual==expected and h(actual)==cohort["input_sha256"][v]
    return gold


def audit(cohort,report,folder):
    gold=cohort_check(cohort,folder); rows={r["id"]:r for r in cohort["rows"]}
    baselines={"exact":16,"shortcut":sum(r["shortcut"]==gold[r["id"]] for r in rows.values()),"always_hold":4}
    assert baselines==report["baselines"]
    raw_expected={}; processes=[]
    for d,v in [(1,0),(1,1),(2,0),(2,1)]:
        proc=folder/f"process-{d}-{v}.json"
        if not proc.exists():continue
        p=json.loads(proc.read_text()); processes.append(p)
        assert (p["depth"],p["view"])==(d,v)
        assert p["weight_sha256"]=="ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c"
        assert p["runtime_rev"]=="c7a2009584dce855eb7dece379010e89f1ceb521"
        assert p["input_sha256"]==cohort["input_sha256"][v]
        raw=(folder/f"raw-{d}-{v}.tsv").read_bytes()
        assert h(raw)==p["raw_sha256"]
        lines=raw.decode().splitlines()
        if not p["exit_code"]:assert len(lines)==17 and lines[0].startswith("LOAD\t")
        if len(lines)>1:
            assert any(re.search(r"Using metadata override.*dory2\.num_loops.*= "+str(d)+r"$", text) for text in p["loop_lines"])
        for line in lines:
            if line.startswith("LOAD\t"):continue
            parts=line.split("\t")
            if len(parts)!=11 and p["exit_code"]:continue
            ident,n,token,letter,cpu,wall,a,b,c,z,norm=parts
            rid,suffix=ident.rsplit("-",1);key=(rid,d,v)
            assert rid in gold and int(suffix)==v and key not in raw_expected
            logits=list(map(float,[a,b,c,z])); numbers=[*logits,float(norm),float(cpu),float(wall)]
            assert all(math.isfinite(x) for x in numbers) and min(numbers[-2:])>=0
            assert int(n)>0 and int(n)<=1024 and chr(65+logits.index(max(logits)))==letter
            bytes.fromhex(token)
            pred=VALUES[ord(letter)-65 if v==0 else 68-ord(letter)]
            raw_expected[key]=(pred,letter,int(n),token,logits,float(norm),float(cpu),float(wall))
    assert report["processes"]==processes
    seen=set()
    for r in report["receipts"]:
        key=(r["id"],r["depth"],r["view"]);assert key in raw_expected and key not in seen;seen.add(key)
        assert r["label"]==gold[key[0]] and r["prompt_sha256"]==rows[key[0]]["hashes"][key[2]]
        assert tuple(r[k] for k in ("prediction","letter","tokens","raw_hex","logits","normalizer","cpu_s","wall_s"))==raw_expected[key]
    assert seen==set(raw_expected)
    for d in (1,2):
        m=report["metrics"][str(d)]; first={k[0]:v[0] for k,v in raw_expected.items() if k[1:]==(d,0)}
        second={k[0]:v[0] for k,v in raw_expected.items() if k[1:]==(d,1)}
        common=set(first)&set(second)
        correct={i for i in common if first[i]==second[i]==gold[i]}
        holds=sum(gold[i]=="HOLD" for i in correct)
        false=sum(gold[i]=="HOLD" and v!="HOLD" for view in [first,second] for i,v in view.items())
        scores={"both_correct":len(correct),"hold_both":holds,"false_causal_releases":false,
                "per_view_correct":[sum(v==gold[i] for i,v in view.items()) for view in [first,second]],
                "unstable":sum(first[i]!=second[i] for i in common),"stable_wrong":sum(first[i]==second[i]!=gold[i] for i in common),
                "missed_determinate":sum(gold[i]!="HOLD" and v=="HOLD" for view in [first,second] for i,v in view.items()),
                "positions":[dict(Counter(v[1] for k,v in raw_expected.items() if k[1:]==(d,o))) for o in (0,1)],
                "by_scope":{s:sum(rows[i]["scope"]==s for i in correct) for s in ("observations","mechanism")},
                "competent":len(correct)>=14 and holds==4 and len(correct)>baselines["shortcut"] and len(common)==16}
        for k,v in scores.items():assert m[k]==v,(k,m[k],v)
        cpu=sum(p["cpu_s"] for p in processes if p["depth"]==d);wall=sum(p["wall_s"] for p in processes if p["depth"]==d)
        assert (m["cpu_s"],m["wall_s"],m["cpu_per_both_correct"])==(cpu,wall,cpu/len(correct) if correct else None)
    a,b=[report["metrics"][str(d)] for d in (1,2)]
    assert report["deeper_worthwhile"]==(len(seen)==64 and b["both_correct"]>=a["both_correct"]+2 and b["false_causal_releases"]<=a["false_causal_releases"] and a["cpu_per_both_correct"] is not None and b["cpu_per_both_correct"] is not None and b["cpu_per_both_correct"]<a["cpu_per_both_correct"])
    assert sum(p["cpu_s"] for p in processes)<=2401
    complete=len(seen)==64 and len(processes)==4 and all(not p["exit_code"] for p in processes)
    return {"receipts":len(seen),"complete":complete,"independent_counts_match":True,
            "cpu_s":sum(p["cpu_s"] for p in processes),"loop_lines":[p["loop_lines"] for p in processes]}


def challenges(cohort,report,folder):
    result=audit(cohort,report,folder); rejected=[]
    if not report["receipts"]:return {**result,"mutants_rejected":[]}
    for name in ("deleted","duplicate","nonfinite","wrong_hash","wrong_label","wrong_prediction"):
        r=deepcopy(report);rs=r["receipts"]
        if name=="deleted":rs.pop()
        elif name=="duplicate":rs.append(rs[0])
        elif name=="nonfinite":rs[0]["logits"][0]=float("nan")
        elif name=="wrong_hash":rs[0]["prompt_sha256"]="0"*64
        elif name=="wrong_label":rs[0]["label"]="HOLD" if rs[0]["label"]!="HOLD" else "SAME"
        else:rs[0]["prediction"]="HOLD" if rs[0]["prediction"]!="HOLD" else "SAME"
        try:audit(cohort,r,folder)
        except (AssertionError,ValueError,KeyError):rejected.append(name)
    assert len(rejected)==6
    return {**result,"mutants_rejected":rejected}


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("folder",type=Path);ap.add_argument("--cohort-only",action="store_true");args=ap.parse_args()
    folder=args.folder;cohort=json.loads((folder/"cohort.json").read_text())
    if args.cohort_only: print(cohort_check(cohort,folder))
    else:
        auditdata=challenges(cohort,json.loads((folder/"results.json").read_text()),folder)
        (folder/"audit.json").write_text(json.dumps(auditdata,indent=2)+"\n");print(auditdata)
