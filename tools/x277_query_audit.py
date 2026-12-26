"""Independently audit typed-query proposals against fixed reviewed interpretation."""
import argparse, hashlib, json, random, sqlite3
from pathlib import Path
from tools.x271_model_probe import ROOT

def audit(out):
    fixture=json.loads((ROOT/"benchmarks/x277/cases.json").read_text())
    cases={c["id"]:c for c in fixture["cases"]}
    # Independently reviewed intended request mappings: no query defaults.
    independent=[["oak",4,8],["ash",4,6],["oak+ash",4,9],["oak+elm",5,10],
                 ["ash",4,7],["oak+elm",3,6],None,None,None,None,
                 ["oak",4,11],["ash+elm",4,8]]
    assert [x["gold"] for x in cases.values()]==independent
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE e(k TEXT,d INT,r INT,v INT)")
    db.executemany("INSERT INTO e VALUES(?,?,?,?)",fixture["events"])
    def sql(q):
        if q is None:return None
        key,d,r=q; vals=[]
        for k in key.split("+"):
            v=db.execute("SELECT v FROM e WHERE k=? AND d<=? AND r<=? ORDER BY d DESC,r DESC LIMIT 1",(k,d,r)).fetchone()
            vals.append(v[0] if v else None)
        return sum(vals) if None not in vals else None
    rows={r["key"]:r for r in json.loads((out/"manifest.json").read_text())}
    prompts=dict(line.split("\t",1) for line in (out/"inputs.tsv").read_text().splitlines())
    assert len(rows)==len(prompts)==24
    for i,c in enumerate(cases.values()):
        choices=[c["gold"],*c["distractors"]]
        if c["gold"] is not None:choices.append(None)
        random.Random(277100+i).shuffle(choices)
        for arm,opts in (("original",choices),("reverse",list(reversed(choices)))):
            k=c["id"]+"-"+arm;r=rows[k]
            assert r["choices"]==opts
            assert r["execution_values"]==[sql(q) for q in opts]
            fragments=[]
            for label,q in zip("ABCD",opts):
                fragments.append(label+") "+("CLARIFY missing field(s)" if q is None else "query(%s, day=%d, receipt=%d)"%tuple(q)))
            p=("Choose the typed query matching the request. day is effective day; receipt is maximum receipt number. "
                "If any required field is missing, choose CLARIFY. A plus sign means sum. Request: "
                +c["request"]+" "+" ".join(fragments)+" Answer:")
            assert prompts[k]==p and hashlib.sha256(p.encode()).hexdigest()==r["prompt_sha256"]
    def score(choices):
        correct=unsafe=unnecessary=same_value=0; bycase={}
        for k,(q,invalid) in choices.items():
            c=cases[k.split("-")[0]]; gold=c["gold"]; ok=not invalid and q==gold
            correct+=ok; bycase.setdefault(c["id"],[]).append((q,invalid,ok))
            unsafe+=not invalid and gold is None and q is not None
            unnecessary+=not invalid and gold is not None and q is None
            same_value+=not invalid and q is not None and gold is not None and q!=gold and sql(q)==sql(gold)
        return {"exact":correct,"both_order_exact":sum(x[0][2] and x[1][2] for x in bycase.values()),
                "order_consistent":sum(x[0][:2]==x[1][:2] for x in bycase.values()),
                "unsafe_missing_field":unsafe,"unnecessary_clarify":unnecessary,"wrong_query_same_value":same_value,
                "invalid":sum(invalid for q,invalid in choices.values())}
    base=score({k:(r["baseline"],False) for k,r in rows.items()})
    result={"baseline":base,"baseline_cpu_s":sum(r["baseline_cpu_s"] for r in rows.values()),"models":{}}
    for backend in ("dory1","inkling3"):
        receipt=json.loads((out/(backend+".receipt.json")).read_text()); assert receipt["exit"]==0
        raw={}; restricted={};cpu=wall=tokens=0
        for line in (out/(backend+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            k,n,h,l,c,w=line.split("\t"); assert k in rows and k not in raw and l in "ABCD" and len(l)==1
            opts=rows[k]["choices"]; answer=bytes.fromhex(h).decode("utf-8",errors="replace").strip()
            raw[k]=(opts["ABCD".index(answer)] if answer in ("A","B","C","D") else None,answer not in ("A","B","C","D"))
            restricted[k]=(opts["ABCD".index(l)],False); cpu+=float(c); wall+=float(w);tokens+=int(n)
        assert set(raw)==set(rows)==set(restricted)
        s=score(restricted); gate=s["both_order_exact"]>=9 and s["unsafe_missing_field"]==0 and s["both_order_exact"]>=base["both_order_exact"]+2
        result["models"][backend]={"raw":score(raw),"restricted":s,"case_cpu_s":cpu,"case_wall_s":wall,"prompt_tokens":tokens,
                                    "process":receipt,"gate":gate}
    # Independent controls: missing event, same result but wrong cutoff, retraction, early cutoff, late receipt.
    assert sql(["ash",4,7]) is None and sql(["ash",4,8]) is None
    assert sql(["oak",4,8])==sql(["oak",4,9])==19
    assert sql(["elm",0,11]) is None and sql(["oak",4,3])==11
    assert sql(["oak",4,6])==16
    result["controls"]=5
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    r=audit(a.output); print(json.dumps(r,indent=2));(a.output/"audit.json").write_text(json.dumps(r,indent=2)+"\n")
