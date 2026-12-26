"""Separate answer-ledger and rotation audit; alternative navigation cross-check.

Not a separate implementation of the physical transition engine. The author
labels serve as external reference, not independent verification of timing.
"""
import hashlib
import json
import re
import sys
from collections import Counter,defaultdict
from pathlib import Path
from tools.x260_tandem_short import score_prompt,direct_navigation

INPUT="532c292f6c953faaa9b613d374afcdc4da78ed472e50efa8e99aeb1edeaa153e"
KEY="3e5ef799d2a9638e48e7b25cd806fef65c3d0793f5187b772989293bfb61db84"
LETTERS="ABCD"

def read(path,sha):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("source hash")
    rows=[json.loads(l) for l in raw.splitlines()]
    d={x["id"]:x for x in rows}
    if len(d)!=len(rows):raise ValueError("duplicate source")
    return d


def verify(inputs,keys,receipts,alternate=None):
    eligible={k:v for k,v in inputs.items() if "they continue waiting without automatically adding actions" in v["prompt"]}
    if len(inputs)!=1600 or len(keys)!=1600 or set(inputs)!=set(keys) or len(eligible)!=800:raise ValueError("source census")
    d={r["id"]:r for r in receipts}
    if set(d)!=set(eligible) or len(d)!=len(receipts):raise ValueError("receipt census")
    groups=defaultdict(list);counts=Counter();status=Counter();strata=defaultdict(Counter)
    for k,v in eligible.items():
        row=d[k];a=keys[k]
        gold=a["correct_letter"]
        if gold not in LETTERS or type(a["rotation"])!=int or a["rotation"] not in range(4):raise ValueError("answer key")
        opts=re.split(r"(?m)^([A-D])\.\s*\n",v["prompt"].split("[Options]",1)[1].strip())
        if len(opts)!=9:raise ValueError("options")
        content={opts[i]:opts[i+1].strip() for i in range(1,len(opts),2)}
        if alternate is not None and {x:row[x] for x in ("choice","outcomes","shortest_commands","error")}!=alternate[k]:raise ValueError("alternate navigation mismatch")
        chosen=row["choice"]
        if chosen is not None and chosen not in content:raise ValueError("bad choice")
        if row["outcomes"] is None:
            if chosen is not None or row["error"] is None:raise ValueError("invalid abstention")
            counts["unsupported"]+=1
        else:
            if set(row["outcomes"])!=set(LETTERS):raise ValueError("bad outcomes")
            finite=[]
            for c,(t,s) in row["outcomes"].items():
                if s not in ("reached","invalid","deadlock","cap") or (s=="reached")!=(type(t)==int and 0<=t<=512):raise ValueError("bad time")
                if t is not None:finite.append((t,c))
                status[s]+=1
            order=sorted(finite)
            want=order[0][1] if order and (len(order)==1 or order[0][0]<order[1][0]) and not any(x[1]=="cap" for x in row["outcomes"].values()) else None
            if chosen!=want:raise ValueError("winner inconsistent")
        counts["n"]+=1;counts["correct"]+=chosen==gold;counts["answered"]+=chosen is not None
        counts["fixed_a_correct"]+=gold=="A"
        counts["shortest_correct"]+=row["shortest_commands"]==gold
        counts["shortest_answered"]+=row["shortest_commands"] is not None
        group=a["base_group"]
        groups[group].append((a["rotation"],content[gold],content.get(chosen),content))
        goal=re.search(r'"([^"]+)"',v["prompt"].split("[Question]",1)[1])[1]
        category="process" if "has started" in goal else "hold" if "is holding" in goal else "other"
        b=strata[category];b["n"]+=1;b["correct"]+=chosen==gold;b["answered"]+=chosen is not None
    for group,rs in groups.items():
        if len(rs)!=4 or {r[0] for r in rs}!=set(range(4)) or len({r[1] for r in rs})!=1 or len({tuple(sorted(r[3].values())) for r in rs})!=1:raise ValueError("rotation source mismatch")
        counts["groups"]+=1
        counts["consistent_answer_groups"]+=len({r[2] for r in rs})==1 and rs[0][2] is not None
        counts["correct_all_rotations"]+=all(r[1]==r[2] for r in rs)
        counts["consistent_including_abstention"]+=len({r[2] for r in rs})==1
    return {"counts":dict(counts),"plan_status":dict(status),"goal_strata":{k:dict(v) for k,v in strata.items()}}


def controls(inputs,keys,rows,alt):
    bad=[rows[:-1],rows+rows[:1]]
    for field,value in (("id","forged"),("choice","Z"),("error","forged error")):
        r=[x.copy() for x in rows];r[0][field]=value;bad.append(r)
    for r in bad:
        try:verify(inputs,keys,r,alt)
        except ValueError:continue
        raise AssertionError("accepted altered receipt")
    return len(bad)


if __name__=="__main__":
    x=read(sys.argv[1],INPUT)
    # Second geometry solver sees model inputs only. Round-trip tuples to JSON.
    alt={k:json.loads(json.dumps(score_prompt(v["prompt"],direct_navigation))) for k,v in x.items() if "they continue waiting without automatically adding actions" in v["prompt"]}
    keys=read(sys.argv[2],KEY)
    rows=json.loads(Path(sys.argv[3]).read_bytes())
    print(json.dumps({**verify(x,keys,rows,alt),"alternate_navigation_rows":len(alt),"controls_rejected":controls(x,keys,rows,alt)},sort_keys=True))
