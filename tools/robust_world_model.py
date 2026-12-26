"""X105 candidate, deterministic symbolic likelihood and action verification."""
import argparse
import gzip
import itertools
import json
import math
import random
import time
from pathlib import Path

SEEDS=range(10500,10564)
BUDGETS=(0,4,8,12,16)
POLICIES=("stale","narrow-window","expanded-window","expanded-cumulative","narrow-verified","expanded-verified","check-all")
ALL=(1<<32)-1

def table(predicate):
    return sum(int(predicate(s))<<s for s in range(32))

def conjunction(mask):
    return table(lambda s:s&mask==mask)

def families():
    narrow=sorted({conjunction(m) for m in range(32)})
    expanded=sorted(set(narrow)|{a|b for a,b in itertools.combinations_with_replacement(narrow,2)}|
                    {table(lambda s,a=a,b=b:bool(s&(1<<a))!=bool(s&(1<<b))) for a,b in itertools.combinations(range(5),2)})
    return narrow,expanded

def label(rule,s):return (rule>>s)&1

def world(seed):
    rng=random.Random(seed);a,b=rng.sample(range(5),2)
    old=conjunction((1<<a)|(1<<b))
    drift=seed%4;noise=(seed//4)%2
    if drift==0:new=old
    elif drift==1:new=conjunction((1<<a)|(1<<rng.choice([i for i in range(5) if i not in (a,b)])))
    elif drift==2:new=table(lambda s:bool(s&((1<<a)|(1<<b))))
    else:new=table(lambda s:bool(s&(1<<a))!=bool(s&(1<<b)))
    order=list(range(32));rng.shuffle(order);panel=order[:16];test=order[16:]
    seq=panel.copy();random.Random(seed+10000).shuffle(seq)
    flips=set(random.Random(seed+20000).sample(range(16),2)) if noise else set()
    oldlog=[(s,label(old,s)) for s in panel]
    newlog=[(s,label(new,s)^(i in flips)) for i,s in enumerate(seq)]
    return dict(seed=seed,drift=drift,noise=noise,old=old,new=new,panel=panel,test=test,oldlog=oldlog,newlog=newlog,flips=sorted(flips))

def posterior(family,evidence):
    errors=[sum(label(h,s)!=y for s,y in evidence) for h in family]
    minimum=min(errors)
    # Integer exact likelihood ratios, scaled to most unlikely hypothesis.
    weights=[7**(max(errors)-e) for e in errors];total=sum(weights)
    entropy=-sum((w/total)*math.log2(w/total) for w in weights)
    probs=[sum(w for h,w in zip(family,weights) if label(h,s))/total for s in range(32)]
    # exact comparison prevents edge-case rounding at the registered cutoff
    proposal=[int(10*sum(w for h,w in zip(family,weights) if label(h,s))>=9*total) for s in range(32)]
    return dict(prob=probs,propose=proposal,min_mismatch=minimum,entropy=entropy,candidates=len(family),
                model_bytes=len(json.dumps(list(zip(family,weights)),separators=(",",":")).encode()))

def run(output,timing):
    start=time.perf_counter();narrow,expanded=families();worlds=[];rows=[]
    for seed in SEEDS:
        w=world(seed);worlds.append(w)
        for b in BUDGETS:
            evidence=w["oldlog"]+w["newlog"][:b];recent=evidence[-16:]
            models={"narrow-window":posterior(narrow,recent),"expanded-window":posterior(expanded,recent),
                    "expanded-cumulative":posterior(expanded,evidence)}
            models["narrow-verified"]=models["narrow-window"]
            models["expanded-verified"]=models["expanded-window"]
            for policy in POLICIES:
                met=models.get(policy)
                for s in w["test"]:
                    true=label(w["new"],s)
                    if policy=="check-all":p=1;prob=None;checked=1
                    elif policy=="stale":p=label(w["old"],s);prob=float(p);checked=0
                    else:p=met["propose"][s];prob=met["prob"][s];checked=int(p and policy.endswith("verified"))
                    final=int(p and (true if checked else 1))
                    rows.append(dict(seed=seed,budget=b,policy=policy,state=s,prob=prob,proposal=p,checked=checked,final=final,true=true,
                                     min_mismatch=met["min_mismatch"] if met else None,entropy=met["entropy"] if met else None,
                                     candidates=met["candidates"] if met else None,model_bytes=met["model_bytes"] if met else None))
    payload=dict(worlds=worlds,rows=rows,families={"narrow":len(narrow),"expanded":len(expanded)})
    output.write_bytes(gzip.compress(json.dumps(payload,sort_keys=True,separators=(",",":")).encode(),mtime=0))
    timing.write_text(json.dumps(dict(candidate_wall=time.perf_counter()-start,rows=len(rows))))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);p.add_argument("timing",type=Path);a=p.parse_args();run(a.output,a.timing)
