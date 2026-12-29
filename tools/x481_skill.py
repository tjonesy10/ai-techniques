"""Active query selection for demonstration-fitted text skills on disjoint source tasks."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import resource
import time
import numpy as np
from tools.x479_pbe import synthesize,execute,rank,digest
from runtime.wsp_text import compile_program,core
from runtime.wsp_skill_registry import Registry

GROUPS={"City","Log","Phrase","Rating","State","Song","Url","UserAgent","ZipCode"}
FEATURES={"Casing","Concatenation","Substring"}
POLICIES=("active","hash","short","full")
DTYPE=np.float32

def source_tasks(root,cohort):
    groups=GROUPS if cohort=="test" else {"BillingCode"}
    license=(root/"LICENSE").read_text().split("Copyright (c) 2018 Microsoft")[0]
    for meta in sorted((root/"Transformation.Text").glob("*/meta.json")):
        m=json.loads(meta.read_text())
        if (meta.parent.name.split(".")[0] in groups and m.get("Synthetic") is True
            and m.get("Features") and set(m["Features"])<=FEATURES):
            assert ("Transformation.Text\\"+meta.parent.name) in license
            yield meta.parent

def split_rows(examples):
    rows=[(tuple(e["Input"]),e["Output"]) for e in examples]
    if not all(isinstance(y,str) and 1<=len(x)<=4 and all(isinstance(s,str) and len(s)<=128 for s in x) for x,y in rows):
        return None,"shape"
    by={}
    for x,y in rows:
        if x in by and by[x]!=y:
            return None,"conflict"
        by[x]=y
    unique=sorted(by,key=lambda x:(digest(x),x))
    if not 7<=len(unique)<=128:
        return None,"size"
    q=min(8,(len(unique)-3)//2)
    demos=[(x,by[x]) for x in unique[:3]]
    pool=[(x,by[x]) for x in unique[3:3+q]]
    test=[(x,by[x]) for x in unique[3+q:]]
    return (demos,pool,test),None

def fit(demos):
    single,composed=synthesize(demos)
    # Preserve the frozen X479 composed search, not an additional tuned model.
    return composed

def select(policy,candidates,queries):
    # queries contain input tuples only, never labels.
    if policy=="hash" or policy=="full":
        return queries[0]
    if policy=="short":
        return min(queries,key=lambda x:(sum(map(len,x)),digest(x),x))
    def key(x):
        buckets=Counter(execute(p,x) for p in candidates)
        # minimax remaining count, then collision probability numerator,
        # then input length and deterministic tie breaker.
        return (max(buckets.values(),default=0),sum(v*v for v in buckets.values()),
                sum(map(len,x)),digest(x),x)
    return min(queries,key=key)

def predict(candidates,row):
    votes=[execute(p,row) for p in candidates]
    best=votes[0] if votes else None
    unanimous=best if len(votes)>=2 and best is not None and all(v==best for v in votes) else None
    oracle=tuple(votes)
    return best,unanimous,oracle

def bank_hash(p):
    bank=compile_program(p,DTYPE)
    h=hashlib.sha256(core(DTYPE).tobytes())
    for name,val in vars(bank).items():
        h.update(name.encode())
        if isinstance(val,np.ndarray):
            h.update(repr(val.shape).encode())
            h.update(val.tobytes())
        else:h.update(str(val).encode())
    return h.hexdigest()

def evaluate(candidates,test):
    preds=[]; c=Counter()
    for row,y in test:
        best,consensus,votes=predict(candidates,row)
        preds.append([best,consensus])
        for k,v in (("best",best),("consensus",consensus)):
            c[k+"_correct"]+=v==y
            c[k+"_held"]+=v is None
            c[k+"_wrong"]+=v is not None and v!=y
        c["candidate_ceiling"]+=y in votes
    for k in ("best","consensus"):
        c[k+"_task_exact"]+=c[k+"_correct"]==len(test)
    return dict(c),preds

def run(root,cohort,out,dbpath):
    start=time.process_time()
    timings=Counter(); total=Counter(); counts={p:Counter() for p in ("initial",*POLICIES)}
    receipts=[]
    dbpath.unlink(missing_ok=True)
    for path in source_tasks(root,cohort):
        data=json.loads((path/"spec.json").read_text())["Examples"]
        split,reason=split_rows(data)
        if split is None:
            total["excluded_"+reason]+=1
            receipts.append({"task":path.name,"excluded":reason})
            continue
        demos,pool,test=split
        total.update(tasks=1,query_pool=len(pool),test_rows=len(test))
        t=time.process_time();initial=fit(demos);timings["initial_fit"]+=time.process_time()-t
        initial_scores,initial_preds=evaluate(initial,test)
        counts["initial"].update(initial_scores)
        task={"task":path.name,"demo_sha":digest(demos),"pool_sha":digest([x for x,y in pool]),
              "test_input_sha":digest([x for x,y in test]),"initial_candidates":initial,"initial_predictions":initial_preds,"policies":{}}
        for policy in POLICIES:
            observations=list(demos); candidates=initial
            remaining=[x for x,y in pool]; labels=dict(pool)
            skill=path.name+":"+policy
            events=[];old_token=None
            t=time.process_time()
            registry=Registry(dbpath)
            token=registry.promote(skill,digest(observations),candidates[0] if candidates else None,bank_hash(candidates[0] if candidates else None),0)
            assert token and registry.current(skill,token)
            registry.close()
            timings["registry"]+=time.process_time()-t
            events.append({"revision":1,"query":None,"candidates":candidates,"token":token,
                           "evidence":digest(observations),"bank":bank_hash(candidates[0] if candidates else None)})
            for i in range(len(pool) if policy=="full" else min(2,len(pool))):
                t=time.process_time();query=select(policy,candidates,remaining);timings[policy+"_select"]+=time.process_time()-t
                label=labels[query]; remaining.remove(query)
                contradicted=bool(candidates and execute(candidates[0],query)!=label)
                surviving=sum(execute(p,query)==label for p in candidates)
                observations.append((query,label))
                t=time.process_time();new=fit(observations);timings[policy+"_fit"]+=time.process_time()-t
                previous=candidates;candidates=new
                pc=counts[policy];pc.update(queries=1,contradicted_best=int(contradicted),
                    old_pool_survivors=surviving,old_pool_size=len(previous),
                    candidate_changed=int((previous[0] if previous else None)!=(new[0] if new else None)),
                    empty_after_query=int(not new))
                t=time.process_time()
                # Close/reopen every revision, then check old/current/corrupt and stale CAS.
                registry=Registry(dbpath)
                old_token=token
                bank=bank_hash(candidates[0] if candidates else None)
                token=registry.promote(skill,digest(observations),candidates[0] if candidates else None,bank,i+1)
                assert token
                current=registry.current(skill,token)
                stale=registry.current(skill,old_token)
                corrupt=registry.current(skill,"0"*64)
                stale_write=registry.promote(skill,digest(observations),None,"invalid",i+1)
                registry.close()
                registry=Registry(dbpath)
                reopened=registry.current(skill,token)
                registry.close()
                timings["registry"]+=time.process_time()-t
                pc.update(current_ok=int(current),stale_rejected=int(not stale),corrupt_rejected=int(not corrupt),
                          stale_write_rejected=int(stale_write is None),reopen_ok=int(reopened))
                events.append({"revision":i+2,"query":query,"candidates":candidates,"token":token,
                               "evidence":digest(observations),"bank":bank,"contradicted_best":contradicted,
                               "surviving":surviving,"checks":[current,not stale,not corrupt,stale_write is None,reopened]})
            t=time.process_time();score,preds=evaluate(candidates,test);timings[policy+"_evaluate"]+=time.process_time()-t
            counts[policy].update(score)
            task["policies"][policy]={"events":events,"predictions":preds}
        receipts.append(task)
    out.write_text(json.dumps(receipts,ensure_ascii=False,sort_keys=True))
    return {"cohort":cohort,"counts":total,"policies":counts,"timings_s":timings,
            "rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "cpu_s":time.process_time()-start,"database_bytes":dbpath.stat().st_size,
            "receipt_sha256":digest(receipts)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("cohort",choices=("dev","test"))
    p.add_argument("out",type=Path)
    p.add_argument("db",type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.source,a.cohort,a.out,a.db),sort_keys=True,indent=2))
