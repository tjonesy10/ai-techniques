"""Rebuild source joins and independently check actual model probability readouts."""
import argparse,copy,json,math,statistics
from pathlib import Path
from tools.x372_fact_reader import prepare,read,DEST,MODES
from tools.x370_fact_closure import Graph,load,norm,sha,js
from tools.x368_cold_routing import BACKENDS
def audit(source,evidence,out):
    manifest,pending,chosen=prepare(source,evidence);assert manifest==read(DEST/"manifest.json")
    data={r["metadata"]["source"]:r for r in load(source,labels=True)}
    by={x["case"]:x for x in manifest["chosen"]};cases={x[0]["id_sha256"]:x for x in pending}
    # Independent evidence availability check by original positions and exact alias normalization.
    packet={x["id"]:x for x in (json.loads(s) for s in (evidence/"evidence.jsonl").read_text().splitlines())}
    availability={}
    for case,r in by.items():
        d=data[r["source"]];g=Graph(d["context"]);assert sha(d["questions"][r["index"]])==r["question_sha256"]
        aliases={norm(v) for v in d["answers"][r["index"]] if isinstance(v,str)}
        availability[case]={m:False if m=="none" else any(g.edges[pos][2] in aliases for pos in packet[case]["packets"][m]["positions"]) for m in MODES}
    report={"models":{},"availability":availability,"audit":{"cases":len(by),"forwards":0,"corruptions_rejected":0}}
    for b in BACKENDS:
        p=read(out/b/"result.json");outer=read(out/b/"outer.json");proc=p["model_process"];r=p["rows"];rs=p["results"]
        assert p["backend"]==b and outer["exit"]==0 and proc["requested"]==36 and set(rs)==set(cases)
        expected=[(sha(m["id_sha256"]+":"+str(i)),m["id_sha256"],i,m["option_digests"][i],s) for m,_,_,ps in pending for i,s in enumerate(ps)]
        assert proc["input_sha256"]==sha("".join(k+"\t2\t"+s+"\n" for k,_,_,_,s in expected))
        pairs={};assert len(r)<=36
        for row,(key,cid,i,opts,_) in zip(r,expected):
            assert (row["key"],row["id"],row["order"],row["options"])==(key,cid,i,opts)
            assert 0<row["tokens"]<=1024 and row["tokens"]==proc["preflight"][key]
            assert row["chosen"] in opts and row["logits"][opts.index(row["chosen"])]==max(row["logits"])
            assert all(math.isfinite(v) for v in row["logits"]+[row["normalizer"]])
            pairs.setdefault(cid,[]).append(row)
        for cid,(m,record,_,_) in cases.items():
            rr=pairs.get(cid,[]);z=rs[cid];assert z["case"]==m["case"] and z["mode"]==m["mode"] and z["gold"]==record["answer_digest"]
            if len(rr)<2:assert z["pair"] is None and not z["correct"];continue
            gold=record["answer_digest"];candidate=min(rr[0]["options"]);probs=[]
            for row in rr:
                i=row["options"].index(candidate);v=row["logits"][i]-row["logits"][1-i]
                probs.append(1/(1+math.exp(-v)) if v>=0 else math.exp(v)/(1+math.exp(v)))
            q=sum(probs)/2;guess=candidate if q>=.5 else max(rr[0]["options"])
            def check(z):
                assert z["correct"]==(guess==gold) and z["pair"]["choice"]==guess and z["pair"]["candidate"]==candidate
                assert abs(z["pair"]["q"]-q)<1e-12 and abs(z["pair"]["gap"]-abs(probs[0]-probs[1]))<1e-12
                assert abs(z["gold_prob"]-(q if gold==candidate else 1-q))<1e-12
            check(z)
            wrong=copy.deepcopy(z);wrong["correct"]=not z["correct"]
            try:check(wrong)
            except AssertionError:report["audit"]["corruptions_rejected"]+=1
            else:raise AssertionError("corruption accepted")
        modes={}
        for m in MODES:
            zz=[x for x in rs.values() if x["mode"]==m];rows=[x for x in r if rs[x["id"]]["mode"]==m];co=sum(x["correct"] for x in zz);complete=sum(x["pair"] is not None for x in zz);cpu=sum(x["cpu_s"] for x in rows)
            modes[m]=dict(correct=co,complete=complete,forwards=len(rows),forward_cpu_s=cpu,cpu_per_correct=cpu/co if co else None,
               mean_probability=statistics.fmean([x["gold_prob"] for x in zz if x["gold_prob"] is not None]) if complete else None,
               mean_order_gap=statistics.fmean([x["pair"]["gap"] for x in zz if x["pair"]]) if complete else None)
        c=modes["current"]["correct"];gates=dict(complete=proc["exit"]==0 and len(r)==36 and all(z["complete"]==6 for z in modes.values()),refresh=c>=modes["refresh"]["correct"]+2,none=c>=modes["none"]["correct"]+2,audit=True)
        report["models"][b]=dict(modes=modes,gates=gates,outer=outer,model_process=proc)
        report["audit"]["forwards"]+=len(r)
    (out/"report.json").write_text(js(report));return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--evidence",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();print(js(audit(a.source,a.evidence,a.output)))
