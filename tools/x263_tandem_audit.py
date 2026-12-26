"""Matched cap, independent physical transitions, and prior BFS retention."""
import hashlib,json,sys,time,resource
from collections import Counter,defaultdict
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_reference as ref
from tools import x262_tandem_search as search
from tools import x262_tandem_audit as audit
from tools import x263_tandem_astar as current
PRIOR="4eba28d4055c703de944ed5c4bfdc5a23a462e91ec22e033adeb0a98b88733aa"

def main():
    start=time.process_time();inp,keyfile,path,priorfile=sys.argv[1:5]
    raw=Path(keyfile).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=audit.KEY_SHA:raise ValueError("key")
    keys={r["id"]:r for r in map(json.loads,raw.splitlines())}
    raw=Path(priorfile).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PRIOR:raise ValueError("prior")
    prior=json.loads(raw);old_search={r["context"]:r for r in prior["search"]};old_rows={r["id"]:r for r in prior["rows"]}
    receipts=json.loads(Path(path).read_bytes());results={r["context"]:r for r in receipts["search"]};rows={r["id"]:r for r in receipts["rows"]}
    groups=search.selected(inp)
    if len(keys)!=3200 or len(rows)!=96 or len(results)!=12 or set(rows)!=set(old_rows) or set(results)!=set(old_search):raise ValueError("census")
    counts=Counter();strata=defaultdict(Counter);dis=Counter();pair=defaultdict(list)
    for k,rs in groups:
        p=rs[0]["prompt"];got=results[k]
        try:
            w=b.parse_world(p);g=b.parse_goal(p)
            alternate=current.astar(w,g,succ=audit.successors,goal_fn=audit.goal_fn)
        except (b.Unsupported,IndexError,KeyError,ValueError) as e:alternate={"status":"unsupported","steps":None,"error":str(e),"witness":[]}
        if {x:v for x,v in got.items() if x!="context"}!=json.loads(json.dumps(alternate)):dis["search"]+=1
        old=old_search[k]
        if old["status"]=="goal":
            counts["prior_bfs_goal"]+=1
            counts["prior_bfs_optimum_matched"]+=got["status"]=="goal" and got["steps"]==old["steps"]
            if got.get("initial_bound",0)>old["steps"]:dis["bound_exceeds_prior_exact"]+=1
        if got["status"]=="goal":
            counts["goal_contexts"]+=1
            if len(got["witness"])!=got["steps"] or not audit.replay(w,g,got["witness"]):raise ValueError("invalid witness")
            counts["witness_replayed"]+=1
        for r in rs:
            row=rows[r["id"]];out,meta,err=search.plan_outcomes(r["prompt"],sim=ref.simulate)
            if json.loads(json.dumps(out))!=row["outcomes"] or meta!=row["meta"] or err!=row["error"]:dis["plans"]+=1
            chosen,baseline=search.choice(out,meta,alternate)
            if chosen!=row["choice"] or baseline!=row["fastest"]:dis["decisions"]+=1
            key=keys[r["id"]];removed=key["condition"]=="removed"
            correct=row["choice"] is not None and ((row["choice"]==meta)==removed)
            prior_correct=old_rows[r["id"]]["choice"] is not None and ((old_rows[r["id"]]["choice"]==meta)==removed)
            for t in (counts,strata[key["condition"]]):
                t["n"]+=1;t["answered"]+=row["choice"] is not None;t["correct"]+=correct
                t["prior_correct"]+=prior_correct;t["prior_correct_retained"]+=prior_correct and correct
                t["false_meta"]+=row["choice"]==meta and not removed
            pair[k].append((key["condition"],key["rotation"],correct))
    for k,rs in pair.items():
        if {(r[0],r[1]) for r in rs}!={(s,i) for s in ("retained","removed") for i in range(4)}:raise ValueError("pair")
        counts["pair_all8_correct"]+=all(r[2] for r in rs)
    print(json.dumps({"counts":dict(counts),"condition":{k:dict(v) for k,v in strata.items()},"disagreement":dict(dis),
                      "audit_cpu_s":time.process_time()-start,"audit_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))

if __name__=="__main__":main()
