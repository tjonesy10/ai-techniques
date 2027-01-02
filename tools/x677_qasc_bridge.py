"""Source-only reviewer interface; structural checks are not entailment."""
import copy
import json
import sys
from pathlib import Path
from tools import x672_qasc_cohorts as q
from tools import x673_qasc_receipt as wire
from tools.x671_qasc_source import digest

PIN = "c5a2057edc5e9dff62a5f58ba636a415c5c09ee057d87cba5272b9ad9af1df29"
STATUSES = {"supported", "ambiguous", "insufficient", "single_fact"}

def inputs(qroot,sroot,manifest):
    raw=manifest.read_bytes()
    if wire.sha(raw)!=PIN: raise ValueError("fresh manifest identity")
    selected=[r for r in wire.strict_json(raw)["selected"] if r["cohort"]=="qualification"]
    data=q.eligible(qroot,sroot)
    if len(selected)!=12 or len({r["id"] for r in selected})!=12: raise ValueError("roster")
    result={}
    for r in selected:
        c=q.canonical(data[r["id"]])
        if digest(c)!=r["content_sha256"]:raise ValueError("source identity")
        result[r["id"]]=(r["content_sha256"],c)
    return result

def validate(rows,decisions):
    if type(decisions)!=list or len(decisions)!=len(rows):raise ValueError("roster count")
    seen=set()
    for d in decisions:
        if set(d)!={"id","content_sha256","status","choice","spans"}:raise ValueError("schema")
        i=d["id"]
        if i not in rows or i in seen:raise ValueError("row")
        seen.add(i)
        h,c=rows[i]
        if h!=d["content_sha256"]:raise ValueError("source")
        if d["status"] not in STATUSES:raise ValueError("status")
        if d["status"]!="supported":
            if d["choice"] is not None or d["spans"]!=[]:raise ValueError("hold carries answer")
            continue
        if type(d["choice"])!=int or not 0<=d["choice"]<len(c[3]):raise ValueError("choice")
        if type(d["spans"])!=list or len(d["spans"])!=2:raise ValueError("span count")
        for fact,s in zip(c[1:3],d["spans"]):
            if set(s)!={"start","end","sha256"}:raise ValueError("span schema")
            a,b=s["start"],s["end"]
            if type(a)!=int or type(b)!=int or not 0<=a<b<=len(fact):raise ValueError("span bounds")
            if not fact[a:b].strip() or wire.sha(fact[a:b].encode())!=s["sha256"]:raise ValueError("span digest")
    return True

def bind(rows,annotations):
    result=[]
    if set(annotations)!=set(rows):raise ValueError("annotation roster")
    for i,(h,c) in rows.items():
        a=annotations[i]
        status,choice,spans=a
        out=[]
        for fact,phrase in zip(c[1:3],spans):
            if fact.count(phrase)!=1:raise ValueError("nonunique span")
            start=fact.index(phrase)
            out.append(dict(start=start,end=start+len(phrase),sha256=wire.sha(phrase.encode())))
        if len(out)!=len(spans):raise ValueError("spans")
        result.append(dict(id=i,content_sha256=h,status=status,choice=choice,spans=out))
    validate(rows,result)
    return result

def controls(rows,decisions):
    index=next((i for i,d in enumerate(decisions) if d["status"]=="supported"),None)
    if index is None:raise ValueError("no supported case to test corruption")
    outcome={}
    for name in ("row","source","bounds","digest","choice","hold_answer"):
        mutated=copy.deepcopy(decisions);d=mutated[index]
        if name=="row":d["id"]="unknown"
        if name=="source":d["content_sha256"]="0"*64
        if name=="bounds":d["spans"][0]["end"]=10**9
        if name=="digest":d["spans"][0]["sha256"]="0"*64
        if name=="choice":d["choice"]=8
        if name=="hold_answer":d["status"]="ambiguous"
        try:validate(rows,mutated)
        except ValueError:outcome[name]=True
        else:outcome[name]=False
    if not all(outcome.values()):raise ValueError("mutation slipped through")
    return outcome

if __name__=="__main__":
    mode,*args=sys.argv[1:]
    rows=inputs(*map(Path,args[:3]))
    if mode=="show":
        print(json.dumps({i:c for i,(h,c) in rows.items()},indent=2))
    elif mode=="bind":
        result=bind(rows,wire.strict_json(Path(args[3]).read_bytes()))
        Path(args[4]).write_bytes(wire.render(result))
    elif mode=="check":
        from collections import Counter
        raw=Path(args[3]).read_bytes()
        d=wire.strict_json(raw);validate(rows,d)
        print(json.dumps(dict(sha256=wire.sha(raw),counts=Counter(x["status"] for x in d),controls=controls(rows,d),rows=len(d),labels_read=0,model_forwards=0),sort_keys=True))
    else:raise ValueError("mode")
