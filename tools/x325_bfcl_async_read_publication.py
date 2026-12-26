"""Delayed worker receipts evaluated against later actual oracle states, no external publication."""
import argparse, collections, json, time
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import *
from tools.x321_bfcl_durable_world import restore
from tools.x324_bfcl_dependency_invalidation import scoped_signature, reference_from_flat

DELAYS=(1,2,3)

def traces(source):
    cls,directory=load_reference(source)
    for ident,initial,turns in load_dialogues(source):
        flat=FlatFS(initial);ref=cls();ref._load_scenario(initial)
        seq=[];stop=False
        for turn,calls in enumerate(turns):
            if stop:break
            for step,raw in enumerate(calls):
                try:
                    name,args=parse_call(raw,cls)
                    before=flat.snapshot()
                    f=flat.operation(name,args);r=getattr(ref,name)(**args)
                    assert f==r and flat.snapshot()==reference_snapshot(ref,directory)
                except (Unsupported,AttributeError,TypeError,SyntaxError):
                    stop=True;break
                seq.append({"turn":turn,"step":step,"op":name,"args":args,"before":before,"after":flat.snapshot(),"output":r})
        yield ident,seq

def trial(source,out,audit=False):
    cls,directory=load_reference(source)
    rows=[];counts={m:collections.Counter() for m in ("blind","event_revision","full_state","scoped")}
    timing=collections.Counter();by_delay=collections.Counter()
    for ident,seq in traces(source):
        for i,r in enumerate(seq):
            if r["op"] not in READ:continue
            op,args=r["op"],r["args"]
            prior=restore(r["before"])
            for delay in DELAYS:
                j=i+delay
                if j>=len(seq):continue
                current=restore(seq[j]["after"])
                ref_current=reference_from_flat(current,cls)
                assert reference_snapshot(ref_current,directory)==current.snapshot()
                current_result=getattr(ref_current,op)(**args)
                assert current.operation(op,args)==current_result
                safe=(prior.rootname,prior.cwd)==(current.rootname,current.cwd) and r["output"]==current_result
                t=time.process_time()
                full=digest(prior.snapshot())==digest(current.snapshot())
                timing["full_state_cpu_s"]+=time.process_time()-t
                t=time.process_time()
                scope=scoped_signature(prior,op,args)==scoped_signature(current,op,args)
                timing["scoped_cpu_s"]+=time.process_time()-t
                by_delay[str(delay)]+=1
                # Blind publishes cached result as current; strict revision treats every later event as new revision.
                policies={"blind":True,"event_revision":False,"full_state":full,"scoped":scope}
                for method,release in policies.items():
                    c=counts[method];c["safe_current"]+=release and safe;c["stale_current"]+=release and not safe
                    c["historical_safe"]+=not release and safe;c["historical_stale"]+=not release and not safe
                row={"id":ident,"turn":r["turn"],"step":r["step"],"op":op,"delay":delay,
                     "next_turn":seq[j]["turn"],"next_step":seq[j]["step"],"call_digest":digest([op,args]),
                     "prior_state":digest(prior.snapshot()),"current_state":digest(current.snapshot()),
                     "result_digest":digest(r["output"]), "safe_current":safe,"policies":policies}
                rows.append(row)
    base=counts["full_state"];s=counts["scoped"];b=counts["blind"]
    gates={"all_delays":len(rows)==121,"unsafe_cases":b["stale_current"]>=20,
           "no_stale_publication":s["stale_current"]==0,
           "ten_more_current":s["safe_current"]>=base["safe_current"]+10,
           "half_needless_holds":s["historical_safe"]<=0.5*base["historical_safe"],
           "cpu_limit":timing["scoped_cpu_s"]<=2*timing["full_state_cpu_s"]}
    report={"counts":{m:dict(c) for m,c in counts.items()},"by_delay":dict(by_delay),"gates":gates,"timing":dict(timing)}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text())
        assert rows==old and all(report[k]==prev[k] for k in ("counts","by_delay"))
        for m,c in counts.items():
            assert c["stale_current"]==sum(r["policies"][m] and not r["safe_current"] for r in old)
            assert c["safe_current"]==sum(r["policies"][m] and r["safe_current"] for r in old)
        (out/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"verified_publication_decisions":len(rows)*4,
            "replicate_timing":dict(timing),"replicate_cost_gate":gates["cpu_limit"]},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();trial(a.source,a.output,a.audit)
