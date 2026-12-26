"""X102: safe diagnostic queries, keeping all new-compatible rule hypotheses."""
import argparse
import gzip
import json
import random
import time
from pathlib import Path
from tools.text_world_model import (candidates, demonstration, extract, effect_logs,
                                    learn_effect, observation, inspect, release, predict, rollout)

ARMS = ("uniform", "balance", "soft", "hard", "oracle")
BUDGETS = (0,1,2,4,8)


def world(seed):
    rng=random.Random(seed)
    old=rng.sample(range(5),2)
    new=old.copy()
    mode=seed%4
    if mode in (1,2):
        new.remove(rng.choice(old))
    if mode in (0,2):
        new.append(rng.choice([i for i in range(5) if i not in old]))
    mapping=list(range(4));rng.shuffle(mapping)
    panel=list(range(32));rng.shuffle(panel)
    return sum(1<<i for i in old),sum(1<<i for i in new),mapping,panel[:16],panel[16:]


def prior_distance(mask,prior):
    return min((mask^m).bit_count() for m in prior)


def choose_probe(arm, panel, used, masks, priors, random_order):
    available=[s for s in panel if s not in used]
    if arm=="uniform":
        return next(s for s in random_order if s in available)
    weights={m: 2**(5-prior_distance(m,priors)) if arm=="soft" else 1 for m in masks}
    return min(available,key=lambda s:(abs(sum(w if s&m==m else -w for m,w in weights.items())),s))


def run(out):
    result={"worlds":[]}; timing={}
    for seed in range(10200,10264):
        old,new,mapping,panel,test=world(seed)
        old_log=demonstration(panel[:12],old,0)
        prior=candidates(extract(old_log))
        elogs=effect_logs(mapping);effects=learn_effect(elogs)
        order=panel.copy();random.Random(seed+50000).shuffle(order)
        w={"seed":seed,"old_log":old_log,"effects":elogs,"arms":{}}
        for arm in ARMS:
            start=time.perf_counter()
            seen=[];diagnostics=[];rows=[]
            masks=list(range(32))
            for k in range(9):
                if k:
                    if arm!="oracle":
                        s=choose_probe(arm,panel,seen,masks,prior,order)
                        d=[observation(s,1),inspect(s),release(s,new)]
                        diagnostics.append(d)
                        seen.append(s)
                        masks=candidates(extract(diagnostics))
                if k not in BUDGETS:continue
                chosen=masks
                if arm=="hard":
                    distances={m:prior_distance(m,prior) for m in masks}
                    chosen=[m for m in masks if distances[m]==min(distances.values())]
                if arm=="oracle":chosen=[new]
                model={"masks":chosen}
                preds=[predict("symbolic",model,s) for s in range(32)]
                trials=[rollout("symbolic",model,s,1,new,mapping,effects) for s in test]
                rows.append({"budget":k,"checks":len(seen),"model":model,
                             "model_bytes":len(json.dumps(model,separators=(",",":")).encode()),
                             "predictions":preds,"trials":trials})
            w["arms"][arm]={"diagnostics":diagnostics,"results":rows}
            timing[arm]=timing.get(arm,0)+time.perf_counter()-start
        result["worlds"].append(w)
    Path(out).write_bytes(gzip.compress(json.dumps(result,sort_keys=True,separators=(",",":")).encode(),mtime=0))
    return timing


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--timing",required=True);a=p.parse_args()
    Path(a.timing).write_text(json.dumps(run(a.out),indent=2))
