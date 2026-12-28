"""Independent publisher label reader and read-only shortlist outcome evaluator."""
import argparse, hashlib, json, resource, time
from pathlib import Path
from tools.x427_sparc_audit import canonical,execute
from tools.x427_sparc_proposals import SOURCE_SHA,db_path
from tools.x428_sparc_candidates import EXCLUDE
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def audit(root,out):
    t=time.process_time();source=root/"dev.json";assert hashlib.sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    labels=json.loads(source.read_text());m=json.loads((out/"manifest.json").read_text())
    receipt=[]
    for r in m["rows"]:
        i=r["index"];row=labels[i];assert i not in EXCLUDE and row["db_id"]==r["db"]
        gold=row["interaction_query"][-1];g=canonical(gold)
        pool=r["pool"];old=r["baseline"];assert len(pool)<=5000 and len(old)==3 and len(set(map(canonical,pool)))==len(pool)
        def rank(choices):return next((j+1 for j,c in enumerate(choices) if canonical(c)==g),None)
        db=db_path(root,r["db"]);gr=execute(db,gold)
        def exrank(choices):
            res=[execute(db,c) for c in choices]
            return next((j+1 for j,x in enumerate(res) if gr and "digest" in gr and x==gr),None),sum(bool(x and "error" in x) for x in res)
        oe,errs=exrank(old);ne,err2=exrank(pool[:10])
        receipt.append(dict(index=i,db=r["db"],gold_sha256=digest(gold),baseline_sha256=[digest(x) for x in old],pool_sha256=digest("\n".join(pool)),top10_sha256=[digest(x) for x in pool[:10]],old_rank=rank(old),expanded_rank=rank(pool),old_exec_rank=oe,expanded_exec_rank=ne,gold_executable=bool(gr and "digest" in gr),errors=errs+err2,pool_size=len(pool),cpu_s=r["cpu_s"]))
    def hit(key,n):return sum(r[key] is not None and r[key]<=n for r in receipt)
    n=len(receipt);metrics=dict(cases=n,eligible=m["eligible"],old_exact3=hit("old_rank",3),expanded_exact1=hit("expanded_rank",1),expanded_exact3=hit("expanded_rank",3),expanded_exact10=hit("expanded_rank",10),expanded_exact_pool=hit("expanded_rank",5000),old_exec3=hit("old_exec_rank",3),expanded_exec10=hit("expanded_exec_rank",10),gold_executable=sum(r["gold_executable"] for r in receipt),old_lost=sum(r["old_rank"] is not None and (r["expanded_rank"] is None or r["expanded_rank"]>10) for r in receipt),errors=sum(r["errors"] for r in receipt),generation_cpu_s=m["cpu_s"],generation_peak_rss_kib=m["peak_rss_kib"],audit_cpu_s=time.process_time()-t,audit_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    metrics["gates"]=dict(cohort=n==24 and len({r["index"] for r in receipt})==24,gold_executable=metrics["gold_executable"]==24,pool=metrics["expanded_exact_pool"]>=12,top10=metrics["expanded_exact10"]>=12,top3=metrics["expanded_exact3"]>=metrics["old_exact3"],no_old_lost=metrics["old_lost"]==0,budget=metrics["generation_cpu_s"]<60 and metrics["generation_peak_rss_kib"]<512*1024)
    (out/"audit.json").write_text(json.dumps(dict(metrics=metrics,receipts=receipt),indent=2)+"\n");print(json.dumps(metrics))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args();audit(a.root.resolve(),a.out)
