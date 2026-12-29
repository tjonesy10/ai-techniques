"""Separate scanner, label function, scoring and selector replay; not a search reproduction."""
from collections import Counter, defaultdict
from copy import deepcopy
import argparse,json,time,resource
from pathlib import Path
from tools.x482_shape import tasks
from tools.audit_x479_pbe import interpret,sha

def label(family,mode,row):
    a,b,c=row
    changed=(mode=="visible" and a in ("A!","2","C?")) or (mode=="hidden" and a=="B")
    if family=="select":return (b,c)[changed]
    if family=="case":return "".join(ch.lower() if changed else ch.upper() for ch in b)
    return ":".join((c,b) if changed else (b,c))
def sig(row):
    import re
    return tuple(re.sub(r"(.)\1+",r"\1","".join("L" if "a"<=c.lower()<="z" else "D" if "0"<=c<="9" else "S" if c.isspace() else "P" for c in field)) for field in row)
def inspect(item,task,family,mode,groups):
    assert item["task"]==task
    demos,pool,test=groups
    ct={}
    for policy,arm in item["arms"].items():
        fit=item["initial"];obs=[(x,label(family,mode,x)) for x in demos]
        assert len(fit)<=32 and all(interpret(p,x)==y for p in fit for x,y in obs)
        remain=list(pool);bad=False
        assert len(arm["events"])==(0 if policy=="initial" else len(pool) if policy=="full" else 2)
        for e in arm["events"]:
            seen={sig(x) for x,y in obs}
            def key(x):
                votes=[interpret(p,x) for p in fit]
                # pairwise equality rather than bucket-count implementation
                counts=[sum(a==b for b in votes) for a in votes]
                dis=(max(counts,default=0),sum(counts))
                h=sha(x);n=sum(map(len,x));new=sig(x) in seen
                return {"hash":(h,x),"full":(h,x),"short":(n,h,x),"active":(*dis,n,h,x),
                        "shape":(new,n,h,x),"hybrid":(new,*dis,n,h,x)}[policy]
            q=min(remain,key=key)
            assert list(q)==e["q"]
            y=label(family,mode,q);assert y==e["y"]
            contradiction=all(interpret(p,q)!=y for p in fit)
            assert contradiction==e["contradiction"];bad |= contradiction
            obs.append((q,y));remain.remove(q);fit=e["ps"]
            assert len(fit)<=32 and all(interpret(p,x)==v for p in fit for x,v in obs)
        seen={sig(x) for x,y in obs}
        c=Counter(queries=len(arm["events"]),shapes=len(seen),contradicted=int(bad),tasks=1)
        assert len(arm["predictions"])==len(test)
        for x,pred in zip(test,arm["predictions"]):
            votes=[interpret(p,x) for p in fit];y=label(family,mode,x)
            b=votes[0] if votes else None
            con=b if len(votes)>1 and b is not None and len(set(votes))==1 else None
            safe=con if not bad and sig(x) in seen else None
            assert pred==[b,con,safe]
            c["rows"]+=1;c["ceiling"]+=y in votes
            for k,v in zip(("best","consensus","guarded"),pred):
                c[k+("_held" if v is None else "_correct" if v==y else "_wrong")]+=1
        ct[policy]=c
    return ct
def run(path):
    start=time.process_time(); data=json.loads(path.read_text()); all_tasks=list(tasks());assert len(data)==len(all_tasks)
    total=defaultdict(Counter);mutants=0
    for item,t in zip(data,all_tasks):
        ct=inspect(item,*t)
        for policy,c in ct.items():
            total[t[2]+":"+policy].update(c);total["all:"+policy].update(c)
        for field in ("q","y","contradiction","predictions"):
            m=deepcopy(item)
            if field=="predictions":m["arms"]["hybrid"][field][0][0]="impossible-mutation"
            else:
                e=m["arms"]["hybrid"]["events"][0]
                e[field]=not e[field] if field=="contradiction" else "impossible-mutation"
            try:inspect(m,*t)
            except AssertionError:mutants+=1
            else:raise AssertionError("mutant accepted")
    return {"counts":{k:dict(v) for k,v in total.items()},"receipt_sha256":sha(data),"mutants_rejected":mutants,"cpu_s":time.process_time()-start,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt",type=Path);a=p.parse_args();print(json.dumps(run(a.receipt),sort_keys=True,indent=2))
