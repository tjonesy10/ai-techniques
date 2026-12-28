"""Replay captured sequential decisions, verify budgets and external target."""
import argparse, collections, json, hashlib, time
from pathlib import Path
from tools.x432_nested_audit import read_model, reference, checked, close, decode, unique
from tools.x433_incremental_probe import cohort, prompt, grammar, position_grammar, next_grammar, next_prompt

def audit(source,out):
    start=time.process_time()
    rows=cohort(source);load,calls=read_model(out/"calls.tsv")
    raw_receipts=json.loads((out/"inputs.json").read_text());inputs={x["id"]:x for x in raw_receipts}
    case_list=json.loads((out/"cases.json").read_text());cases={(x["id"],x["arm"]):x for x in case_list}
    assert len(cases)==len(case_list)==24 and len(inputs)==len(raw_receipts)==len(calls)
    seen=set();stats={a:collections.Counter() for a in ("raw","pos","feedback")};records=[];source_checks=collections.Counter()
    def verify(id,p,g,cap):
        rec=calls[id];given=inputs[id];seen.add(id)
        assert given==dict(id=id,prompt_sha256=hashlib.sha256(p.encode()).hexdigest(),grammar_sha256=hashlib.sha256(g.encode()).hexdigest(),cap=cap)
        assert 0<=rec["output_tokens"]<=cap
        return rec
    for r in rows:
        id=r["sample_id"];gold=r["gold_answer"]
        try:ref=reference(r)
        except (ValueError,KeyError):ref=None
        v,n=checked(r,ref,cap=64)
        source_checks.update({"answer":int(close(v,gold)),"dependent":int(n>0),"over_cap":int(ref is not None and len(ref)>6)})
        item={"id":id,"source_steps":len(ref) if ref is not None else None}
        for arm in stats:
            receipt=cases[(id,arm)];step=[];vals=[];remaining=96;complete=False;valid=False;err="";used=[]
            if arm!="feedback":
                rec=verify(id+"-"+arm,prompt(r),grammar(r) if arm=="raw" else position_grammar(r),96);used.append(rec)
                try:step=decode(rec["raw"]);complete=True
                except (ValueError,TypeError):step=None
                err=rec["stop"]
            else:
                for index in range(1,7):
                    if remaining<1:break
                    k=id+"-feedback-"+str(index)
                    rec=verify(k,next_prompt(r,step,vals),next_grammar(r,index),remaining);used.append(rec);remaining-=rec["output_tokens"]
                    try:
                        obj=json.loads(rec["raw"],object_pairs_hook=unique)
                        if obj=={"stop":True}:
                            assert step;complete=True;err="stop";break
                        if type(obj)!=dict or set(obj)!={"step"}:raise ValueError("shape")
                        candidate=step+[obj["step"]];value,_=checked(r,candidate)
                        if value is None:raise ValueError("execution")
                        step=candidate;vals.append(value);err="step_limit" if index==6 else "budget"
                        if index==6:complete=True
                    except (ValueError,TypeError,ArithmeticError):err="invalid";break
                assert step==receipt["steps"]
            assert err==receipt["reason"] or (err=="" and receipt["reason"]=="cap")
            v,n=checked(r,step);valid=v is not None
            match=valid and step==ref
            answer=valid and close(v,gold)
            forward=False
            if isinstance(step,list):
                forward=any(isinstance(s,list) and any(isinstance(x,str) and x.startswith("r") and x[1:].isdigit() and int(x[1:])>=i for x in s[1:]) for i,s in enumerate(step,1))
            accepted=match and answer and n>0 and complete
            flags=dict(complete=complete,executable=bool(valid),forward=forward,exact=bool(match),answer=bool(answer),accepted=bool(accepted),dependent=n>0)
            item[arm]={**flags,"reason":err,"calls":len(used),"steps":len(step) if isinstance(step,list) else 0}
            stats[arm].update({"cases":1,**{k:int(v) for k,v in flags.items()},"calls":len(used),"output_tokens":sum(x["output_tokens"] for x in used),"input_tokens":sum(x["input_tokens"] for x in used),"cpu_s":sum(x["cpu_s"] for x in used),"runner_cpu_s":receipt["runner_cpu_s"]})
            assert sum(x["output_tokens"] for x in used)<=96
        records.append(item)
    assert seen==set(calls)
    r,p,f=[stats[k] for k in ("raw","pos","feedback")]
    # A partial valid prefix is not accepted without explicit stop or full six steps.
    regress=sum(x["pos"]["accepted"] and not x["feedback"]["accepted"] for x in records)
    gates=dict(source=source_checks["answer"]>=7,position_reference=p["forward"]==0,feedback_reference=f["forward"]==0,
               feedback_gain=f["accepted"]>=max(r["accepted"],p["accepted"])+2,no_regress=regress==0,
               cost=p["accepted"]>0 and f["accepted"]>0 and (f["cpu_s"]+f["runner_cpu_s"])/f["accepted"]<=2*(p["cpu_s"]+p["runner_cpu_s"])/p["accepted"])
    return dict(arms=stats,source=source_checks,gates=gates,regressions=regress,load=load,records=records,audit_cpu_s=time.process_time()-start)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    x=audit(a.source,a.out);(a.out/"audit.json").write_text(json.dumps(x,indent=2)+"\n");print({k:v for k,v in x.items() if k!="records"})
