"""Label comparison only; does not certify semantic entailment."""
import copy
from collections import Counter
from pathlib import Path
import sys
from tools import x677_qasc_bridge as b, x673_qasc_receipt as w
from tools.x671_qasc_source import QASC, open_pinned, norm

DECISIONS = "211f3b1a9e24deb60f49af10cdca20c798b25b8625682d3fe5b605ad5e475537"

def frozen(rows,raw):
    if w.sha(raw)!=DECISIONS: raise ValueError("decision pin")
    d=w.strict_json(raw)
    b.validate(rows,d)
    return d

def targets(rows,data):
    if len(data)!=len(rows) or {r["id"] for r in data}!=set(rows):
        raise ValueError("label roster")
    result={}
    for r in data:
        i=r["id"]; c=r["choices"]
        if set(c)!={"label","text"} or len(c["label"])!=8 or set(c["label"])!=set("ABCDEFGH") or len(c["text"])!=8:
            raise ValueError("label schema")
        opts=rows[i][1][3]
        if sorted(c["text"],key=lambda x:(norm(x),x))!=opts or len(set(c["text"]))!=8:
            raise ValueError("option identity")
        if r["answerKey"] not in c["label"]:raise ValueError("answer key")
        result[i]=dict(zip(c["label"],c["text"]))[r["answerKey"]]
    return result

def literal(c):
    matches=[i for i,o in enumerate(c[3]) if any(" "+norm(o)+" " in " "+norm(f)+" " for f in c[1:3])]
    return matches[0] if len(matches)==1 else None

def grade(rows,d,t):
    b.validate(rows,d)
    if set(t)!=set(rows):raise ValueError("target roster")
    records=[]
    for x in d:
        i=x["id"];c=rows[i][1];opts=c[3]
        if t[i] not in opts:raise ValueError("target option")
        records.append(dict(id=i,status=x["status"],target=opts.index(t[i]),bridge=x["choice"],literal=literal(c)))
    counts={}
    for arm in ("bridge","literal"):
        a=Counter("hold" if r[arm] is None else "correct" if r[arm]==r["target"] else "wrong" for r in records)
        counts[arm]={k:a[k] for k in ("correct","wrong","hold")}
        # Alternative exact-text recount, not a separate semantic judge.
        correct={r["id"] for r in records if r[arm] is not None and rows[r["id"]][1][3][r[arm]]==t[r["id"]]}
        held={r["id"] for r in records if r[arm] is None}
        if counts[arm]!=dict(correct=len(correct),hold=len(held),wrong=len(rows)-len(correct|held)):
            raise ValueError("recount")
    pairs=Counter(("H" if r["bridge"] is None else "C" if r["bridge"]==r["target"] else "W")+("H" if r["literal"] is None else "C" if r["literal"]==r["target"] else "W") for r in records)
    return dict(records=records,counts=counts,paired=dict(pairs),label_rows=len(records),reserve_label_rows=0,model_forwards=0,semantic_judge="pending")

def controls(rows,d,raw,data):
    results={}
    for name in ("decision_bytes","bool_choice","duplicate","option","label","outside_roster"):
        m=copy.deepcopy(data);f=copy.deepcopy(d)
        try:
            if name=="decision_bytes":frozen(rows,raw+b" ")
            elif name=="bool_choice":
                next(x for x in f if x["status"]=="supported")["choice"]=True;b.validate(rows,f)
            else:
                if name=="duplicate":m[0]=copy.deepcopy(m[1])
                if name=="option":m[0]["choices"]["text"][0]+=" altered"
                if name=="label":m[0]["answerKey"]="Z"
                if name=="outside_roster":m[0]["id"]="outside-qualification"
                targets(rows,m)
        except ValueError:results[name]=True
        else:results[name]=False
    if not all(results.values()):raise ValueError("controls")
    return results

def main(qroot,sroot,manifest,decisions,out):
    import pyarrow.parquet as pq
    rows=b.inputs(qroot,sroot,manifest)
    raw=decisions.read_bytes();d=frozen(rows,raw)
    open_pinned(qroot,"validation",QASC["validation"])
    data=pq.read_table(qroot/"validation.parquet",columns=["id","answerKey","choices"],filters=[("id","in",list(rows))]).to_pylist()
    result=grade(rows,d,targets(rows,data))
    result["controls"]=controls(rows,d,raw,data)
    result["decision_sha256"]=w.sha(raw);result["gate"]=True
    out.write_bytes(w.render(result))

if __name__=="__main__":main(*map(Path,sys.argv[1:]))
