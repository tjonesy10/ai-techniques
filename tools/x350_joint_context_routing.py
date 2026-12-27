"""Jointly selected current/history routing on preregistered X349 paired readouts."""
import argparse,collections,hashlib,json,math,time
from pathlib import Path
from tools.x349_domain_calibration import DOMAINS,cert_bound
from tools.x345_span_evidence import cut
ROOT=Path(__file__).resolve().parents[1]
METHODS=("stagewise","joint","capped")
def passed(x,t):return t=="always" or (t is not None and x>=t)
def pairs(rows):
    by=collections.defaultdict(dict)
    for r in rows:
        key=(r["domain"],r["split"],r["qid"]);assert r["arm"] not in by[key];by[key][r["arm"]]=r
    assert len(by)==672
    for key,v in by.items():
        assert v.keys()=={"current","history"}
        a,b=v["current"],v["history"];assert all(a[k]==b[k] for k in ("source","answerable","qid","domain","split"))
        assert min(a["stage_cpu_s"],b["stage_cpu_s"])>=0
    return by
def route(items,thresholds,method="route"):
    out=[]
    for k,v in items:
        c,h=v["current"],v["history"];t1,t2=thresholds
        # Declined/no eligible policy can hold without executing the model.
        if t1 is None and t2 is None:choice=None;fallback=False;cpu=0.
        elif method=="history":
            choice=h if passed(h["score"],t2) else None;fallback=True;cpu=h["stage_cpu_s"]
        else:
            fallback=not passed(c["score"],t1) and t2 is not None
            choice=c if passed(c["score"],t1) else h if fallback and passed(h["score"],t2) else None
            cpu=c["stage_cpu_s"]+(h["stage_cpu_s"] if fallback else 0)
        out.append(dict(qid=k[2],domain=k[0],split=k[1],source=c["source"],answerable=c["answerable"],choice=choice["arm"] if choice else "HOLD",correct=bool(choice and choice["exact"]),fallback=fallback,cpu_s=cpu))
    return out
def statistics(rows):
    accepted=[r for r in rows if r["choice"]!="HOLD"];c=sum(r["correct"] for r in accepted);w=len(accepted)-c
    groups=collections.defaultdict(list)
    for r in accepted:groups[r["source"]].append(r)
    clean=sum(all(r["correct"] for r in v) for v in groups.values());cpu=sum(r["cpu_s"] for r in rows);fb=sum(r["fallback"] for r in rows)
    return dict(correct=c,wrong=w,released=len(accepted),hold=len(rows)-len(accepted),impossible_released=sum(not r["answerable"] for r in accepted),precision=c/len(accepted) if accepted else None,group_clean=clean,group_released=len(groups),fallback=fb,fallback_rate=fb/len(rows),cpu_s=cpu,cpu_per_correct=cpu/c if c else None)
def grid(rows,arm):
    scores=sorted({v[arm]["score"] for k,v in rows})
    return ["always"]+sorted({scores[(i*(len(scores)-1))//10] for i in range(11)})+[None]
def fit(items,cap=None):
    best=None
    for t1 in grid(items,"current"):
        for t2 in grid(items,"history"):
            s=statistics(route(items,(t1,t2)))
            if s["correct"]<12 or s["precision"]<.8 or (cap is not None and s["fallback_rate"]>cap):continue
            # Conservative tie break: prioritize more correct/fewer wrong, fewer fallback,
            # then higher current and fallback thresholds (stable grid ordering).
            def rank(t):return math.inf if t is None else -math.inf if t=="always" else t
            key=(s["correct"],-s["wrong"],-s["fallback"],rank(t1),rank(t2))
            if best is None or key>best[0]:best=(key,[t1,t2],s)
    return [None,None] if best is None else best[1]
def compute(rows):
    pp=pairs(rows);out=[];domains={}
    for d in DOMAINS:
        by={s:[(k,v) for k,v in pp.items() if k[:2]==(d,s)] for s in ("fit","cert","held")}
        f=by["fit"];cert=by["cert"];h=by["held"]
        stage=[cut([v[a] for _,v in f]) for a in ("current","history")]
        ts={"stagewise":stage,"joint":fit(f),"capped":fit(f,.6)}
        result={}
        for m,t in ts.items():
            rs=route(cert,t);stats=statistics(rs);lower=cert_bound(stats["group_clean"],stats["group_released"],alpha=.05/9);approved=stats["correct"]>=12 and lower>=.8
            result[m]=dict(thresholds=t,fit=statistics(route(f,t)),cert=stats,group_clean_lower_bound=lower,approved=approved)
            for scope,policy in (("candidate",t),("checked",t if approved else [None,None])):
                rr=route(h,policy);out.extend(dict(r,method=m,scope=scope) for r in rr);result[m][scope]=statistics(rr)
        for n,t,mode in (("current_native",[0.,None],"route"),("history_native",[None,0.],"history"),("current_local",[stage[0],None],"route"),("history_local",[None,stage[1]],"history")):
            rr=route(h,t,mode);out.extend(dict(r,method=n,scope="candidate") for r in rr);result[n]=dict(candidate=statistics(rr))
        domains[d]=result
    aggregate={}
    for m in (*METHODS,"current_native","history_native","current_local","history_local"):
        aggregate[m]={scope:statistics([r for r in out if r["method"]==m and r["scope"]==scope]) for scope in ("candidate","checked") if any(r["method"]==m and r["scope"]==scope for r in out)}
    s=aggregate["stagewise"]["candidate"];j=aggregate["joint"]["candidate"];c=aggregate["capped"]["candidate"];k=aggregate["capped"]["checked"];h=aggregate["history_local"]["candidate"]
    gates=dict(joint_correct_gain=j["correct"]>=s["correct"]+5,joint_wrong_nonincrease=j["wrong"]<=s["wrong"],capped_budget=c["fallback_rate"]<=.6,capped_correct_retention=c["correct"]>=h["correct"]-3,capped_precision=c["precision"] is not None and c["precision"]>=.8,capped_cost=c["cpu_per_correct"] is not None and h["cpu_per_correct"] is not None and c["cpu_per_correct"]<=.9*h["cpu_per_correct"],checked_correct=k["correct"]>=24,checked_precision=k["precision"] is not None and k["precision"]>=.8)
    return out,dict(domains=domains,aggregate=aggregate,gates=gates,rows=len(out))
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args()
    raw=(a.source/"rows.jsonl").read_bytes();r=json.loads((a.source/"report.json").read_text());audit=json.loads((a.source/"audit.json").read_text())
    assert audit["verified_rows"]==1344 and audit["verified_cases"]==672
    # Bind audited upstream receipt to the recorded original run, not arbitrary file.
    ledger=[json.loads(x) for x in (ROOT/"data/runs.jsonl").read_text().splitlines()]
    prior=next(x for x in ledger if x["id"]=="RUN-X349-heldout-001")
    assert hashlib.sha256(raw).hexdigest()==prior["metrics"]["receipt_sha256"]
    rows=[json.loads(l) for l in raw.splitlines()];assert len(rows)==1344
    tick=time.process_time();out,report=compute(rows);report["policy_cpu_s"]=time.process_time()-tick;report["upstream_receipt_sha256"]=hashlib.sha256(raw).hexdigest()
    a.output.mkdir(parents=True,exist_ok=True)
    if a.audit:
        archived=json.loads((a.output/"report.json").read_text())
        assert out==[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()]
        assert all(archived[k]==v for k,v in report.items() if k!="policy_cpu_s")
        (a.output/"audit.json").write_text(json.dumps(dict(verified_decisions=len(out),upstream_readouts=len(rows),verified_domains=3,policy_candidates=9),indent=2)+"\n")
    else:
        (a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in out));(a.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
