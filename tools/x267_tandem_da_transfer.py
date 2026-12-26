"""Development transfer of unchanged X266 goal normalization into X261 DA."""
import hashlib,json,resource,sys,time
from collections import Counter
from pathlib import Path
from tools import x260_tandem_short as b
from tools import x261_tandem_empty as c
from tools import x261_tandem_reference as ref
from tools import x260_tandem_short_audit as audit
from tools import x266_tandem_recipe_goal as repair

PRIOR="0e0d44a9fc57af7202263cb7e032fcac621a5c15bb7a8177a897cf9b6a3b6289"

def score(p,independent=False):
    try:
        g=repair.independent_goals(p) if independent else repair.goals(p)
        opts=ref.options(p) if independent else c.options(p)
        sim=ref.simulate if independent else c.simulate
        outcomes={k:sim(p,pr,g) for k,pr in opts.items()}
    except (b.Unsupported,IndexError,KeyError,ValueError) as e:
        return {"error":str(e),"choice":None,"outcomes":None,"shortest_commands":None}
    finite=sorted((t,k) for k,(t,s) in outcomes.items() if s=="reached")
    choice=finite[0][1] if finite and (len(finite)==1 or finite[0][0]<finite[1][0]) and not any(v[1]=="cap" for v in outcomes.values()) else None
    short=min(opts,key=lambda k:(sum(len(pr) for pr in opts[k]),k))
    return dict(choice=choice,outcomes=outcomes,shortest_commands=short,error=None)

def run(inp,mode):
    inputs=audit.read(inp,audit.INPUT)
    fn=c.score if mode=="baseline" else score
    return [dict(id=r["id"],**fn(r["prompt"])) for r in inputs.values() if b.SHORT in r["prompt"]]

def check(inp,keyfile,basefile,candfile):
    start=time.process_time()
    inputs=audit.read(inp,audit.INPUT);keys=audit.read(keyfile,audit.KEY)
    raw=Path(basefile).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PRIOR:raise ValueError("baseline not exact X261 receipt")
    base=json.loads(raw);cand=json.loads(Path(candfile).read_bytes())
    base_alt={k:json.loads(json.dumps(ref.score(r["prompt"]))) for k,r in inputs.items() if b.SHORT in r["prompt"]}
    cand_alt={k:json.loads(json.dumps(score(r["prompt"],independent=True))) for k,r in inputs.items() if b.SHORT in r["prompt"]}
    base_report=audit.verify(inputs,keys,base,base_alt);cand_report=audit.verify(inputs,keys,cand,cand_alt)
    old={r["id"]:r for r in base};changed=Counter();changed_groups=set();counts=Counter()
    for row in cand:
        k=row["id"];p=inputs[k]["prompt"];prior=old[k]
        typed=b.parse_goal(p)
        try:g=repair.goals(p);alternate=repair.independent_goals(p)
        except b.Unsupported:g=alternate=None
        if g!=alternate:raise ValueError("independent goal mismatch")
        diff=typed!=g
        if not diff and prior!=row:raise ValueError("unchanged goal changed receipt")
        if diff:changed_groups.add(keys[k]["base_group"])
        gold=keys[k]["correct_letter"];correct=row["choice"]==gold;was=prior["choice"]==gold
        for t in (counts,changed if diff else Counter()):
            t.update(n=1,answered=int(row["choice"] is not None),correct=int(correct),baseline_correct=int(was),prior_correct_retained=int(was and correct),new_correct=int(correct and not was),new_wrong=int(row["choice"] is not None and not correct and prior["choice"]!=row["choice"]))
    controls=audit.controls(inputs,keys,cand,cand_alt)
    return dict(baseline=base_report,candidate=cand_report,counts=counts,changed=changed,changed_groups=len(changed_groups),independent_receipts_equal=True,corruption_controls_rejected=controls,audit_cpu_s=time.process_time()-start,audit_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

def main():
    mode,inp,*args=sys.argv[1:]
    if mode=="audit":print(json.dumps(check(inp,*args),sort_keys=True));return
    start=time.process_time()
    data=json.dumps(run(inp,mode),separators=(",",":"),sort_keys=True).encode()
    Path(args[0]).write_bytes(data)
    print(json.dumps(dict(cpu_s=time.process_time()-start,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(data).hexdigest())))
if __name__=="__main__":main()
