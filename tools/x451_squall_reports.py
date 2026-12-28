"""Frozen narrow SQUALL transfer into live X450/W0 reports."""
import argparse
import csv
import hashlib
import io
import json
import re
import resource
import sqlite3
import tempfile
import time
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path
from runtime import persistent_worker_confirmation as gate
from tools.x450_confirmed_intent import source, body, submit, reference, state, digest

SQUALL_SHA="ceb244393916dc035a2f71a784c634d6a5fd4595b63e05d3b2fa58883af4f5cd"
WTQ_SHA="7a9a29a784a8b616d27e08b552efa3673fca1b89dffc3d407332ee9049b6c5d0"
WTQ_ROOT="WikiTableQuestions-7d455a5a707b96341ef72aff9428749d443d8aa9"
GRAMMAR=re.compile(r"select count \( (\*|c[1-9][0-9]*) \) from w where (c[1-9][0-9]*) = '((?:[^']|'')*)'")
def norm(s):
    return " ".join(unicodedata.normalize("NFKC",s).lower().split())
def tokens(s):
    return re.findall(r"\w+",norm(s))
def overlap(a,b):
    return len(set(tokens(a)) & set(tokens(b)))
def score(q,cell):
    a,b=" ".join(tokens(q))," ".join(tokens(cell))
    return (int(bool(b) and f" {b} " in f" {a} "),overlap(q,cell))
def propose(q,headers,rows):
    """Only question/schema/source; no SQL annotation or answer."""
    options=[]
    for col,h in enumerate(headers):
        vals=sorted({norm(r[col]) for r in rows})
        if len(vals)!=2 or not all(vals):
            continue
        key=(max(score(q,v) for v in vals),overlap(q,h),-col)
        options.append((key,col,vals))
    if not options:return None
    _,col,vals=max(options)
    ix=max(range(2),key=lambda i:(score(q,vals[i]),-i))
    return col,vals,ix
def verify_inputs(a,b):
    for p,h in ((a,SQUALL_SHA),(b,WTQ_SHA)):
        if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError("source digest")
def audit(t):
    # Independently reconstruct supported meaning and source count, not only scalar.
    if t["supported"]:
        assert t["gold_column"]==t["column"]
        assert t["scope"]==("north","south")[t["values"].index(t["gold_value"])]
        assert t["report"]["scope"]==t["scope"] and t["report"]["metric"]=="count"
        assert t["report"]["value"]==t["target"]==t["count"]
        assert t["revised"]["value"]==t["target"]+1 and t["revised"]["source_rev"]==2
        assert t["old_held"] and t["unsigned_held"] and t["none_held"] and t["replay"]
    else:
        assert t["report"] is None and (t.get("none_held") or t.get("projection_missing"))
def once(a,b):
    start=time.perf_counter();cpu=time.process_time();counts=Counter();trace=[]
    records=json.loads(a.read_text())
    with zipfile.ZipFile(b) as z,tempfile.TemporaryDirectory() as tmp:
        used=set()
        for r in sorted(records,key=lambda r:hashlib.sha256(r["nt"].encode()).hexdigest()):
            match=GRAMMAR.fullmatch(" ".join(x[1] for x in r["sql"]))
            if not match:continue
            agg,col,lit=match.groups();gi=int(col[1:])-1;ci=None if agg=="*" else int(agg[1:])-1
            if r["tbl"] in used:continue
            p1,p2=r["tbl"].split("_")
            try:
                raw=z.read(f"{WTQ_ROOT}/csv/{p1}-csv/{p2}.csv")
                table=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            except (KeyError,UnicodeError):continue
            if len(table)<2:continue
            headers,rows=table[0],table[1:]
            if not all(len(row)==len(headers) for row in rows) or gi>=len(headers) or (ci is not None and (ci>=len(headers) or not all(norm(row[ci]) for row in rows))):continue
            if not re.fullmatch("[0-9]+",str(r["tgt"])):continue
            target=int(r["tgt"]);gold=norm(lit.replace("''","'"))
            # Independent source count; original annotation and target must agree.
            count=sum(norm(row[gi])==gold for row in rows)
            if target!=count or count==0:continue
            used.add(r["tbl"]);counts["eligible"]+=1
            q=" ".join(r["nl"]);candidate=propose(q,headers,rows)
            task=r["nt"];out={"id":task,"table":r["tbl"],"table_sha":hashlib.sha256(raw).hexdigest(),"gold_column":gi,"gold_value":digest(gold),"target":target,"count":count,"supported":False,"report":None,"none_held":False}
            if candidate is None:
                counts["no_projection"]+=1;out["projection_missing"]=True;trace.append(out);continue
            col,vals,ix=candidate;scopes=("north","south")
            mapping=[(scopes[i],v) for i,v in enumerate(vals)]
            projected=[[scopes[vals.index(norm(row[col]))],0,0] for row in rows]
            db=Path(tmp)/f"{task}.db";source(db,1,projected)
            binding=digest([out["table_sha"],col,mapping])
            prompt=f"{q}\nprojection:{binding}"
            o=gate.open_offer(db,task,1,prompt,[[scopes[ix],"count"]])
            assert o["status"]=="opened"
            none=body(task,1,o["digest"],"none");before=state(db)
            assert submit(db,none)=={"status":"none"} and gate.generate(db,task)=={"status":"held"} and state(db)==before
            out.update(column=col,values=[digest(v) for v in vals],proposal=scopes[ix],none_held=True)
            if col!=gi or gold not in vals:
                counts["unmapped"]+=1;trace.append(out);continue
            counts["supported"]+=1;actual=scopes[vals.index(gold)];plan=[actual,"count"]
            counts["top1"]+=int(actual==scopes[ix])
            signed=body(task,1,o["digest"],"select" if actual==scopes[ix] else "correct",plan)
            wrong=dict(signed,plan=[scopes[1-vals.index(gold)],"count"])
            assert gate.approve(db,wrong,gate.sign(signed))=={"status":"held"} and state(db)==before
            assert submit(db,signed)=={"status":"accepted"}
            result=gate.generate(db,task);report=result["report"]
            assert result==dict(status="publish",report=reference(task,1,1,plan,projected))
            assert report["value"]==target and gate.read_current(db,task,report)
            revised=projected+[[actual,0,0]];source(db,2,revised)
            assert not gate.read_current(db,task,report)
            new=gate.generate(db,task)["report"]
            assert new==reference(task,1,2,plan,revised) and gate.read_current(db,task,new)
            before=state(db)
            assert submit(db,signed)=={"status":"replay"} and gate.generate(db,task)==dict(status="reuse",report=new) and state(db)==before
            out.update(supported=True,scope=actual,report=report,revised=new,old_held=True,unsigned_held=True,replay=True,correction=actual!=scopes[ix])
            counts["reports"]+=2;counts["corrections"]+=int(out["correction"]);trace.append(out)
        for t in trace:audit(t)
        corrupt=0
        good=next((t for t in trace if t["supported"]),None)
        if good:
            for k,v in (("scope","invalid"),("target",-1),("old_held",False)):
                try:audit(dict(good,**{k:v}))
                except (AssertionError,ValueError):corrupt+=1
        return dict(counts=dict(counts),trace=trace,corrupt=corrupt,wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();p.add_argument("squall",type=Path);p.add_argument("wtq",type=Path);p.add_argument("out",type=Path);args=p.parse_args()
    verify_inputs(args.squall,args.wtq)
    a=once(args.squall,args.wtq);b=once(args.squall,args.wtq)
    c=a["counts"];n=c.get("supported",0)
    gates={"cohort":c.get("eligible",0)>=30 and n>=20,"coverage":n>=.8*c.get("eligible",0),"correction_gain":c.get("corrections",0)>=3,"reports":n>0 and c.get("reports",0)==2*n,"controls":a["corrupt"]==3,"repeat":a["trace"]==b["trace"] and a["counts"]==b["counts"]}
    trace=a.pop("trace");b.pop("trace");a.update(gates=gates,trace_digest=digest(trace),repeat=b)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"metrics.json").write_text(json.dumps(a,indent=2,sort_keys=True)+"\n")
    (args.out/"receipts.json").write_text(json.dumps(trace,indent=2,sort_keys=True)+"\n")
    print(json.dumps(a,sort_keys=True))
if __name__=="__main__":main()
