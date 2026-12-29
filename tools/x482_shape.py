"""Synthetic paired counterfactuals: query selection is not family identification."""
from collections import Counter, defaultdict
import argparse, json, random, resource, time
from pathlib import Path
from tools.x479_pbe import synthesize, execute, digest

SEEDS=(482001,482002,482003)
FAMILIES=("select","case","concat")
MODES=("plain","visible","hidden")
POLICIES=("active","hash","short","shape","hybrid","full")
def tasks():
    for seed in SEEDS:
        for family in FAMILIES:
            rng=random.Random(f"{seed}:{family}")
            groups=[]
            def word():
                return "".join(rng.choices("aBcDeFgHiJkLmNoPqRsTuVwXyZ",k=rng.randint(3,6)))
            for group in ("demo","pool","test"):
                rows=[]
                tags={"demo":["A"]*3,"pool":["A"]*3+["A!"]*2+["B"]*2+["2"],
                      "test":["A"]*4+["A!"]*4+["B"]*4+["2"]*4+["C?"]*4}[group]
                for i,tag in enumerate(tags):
                    l,r=word(),word()
                    while l.lower()==r.lower():r=word()
                    rows.append((tag,l,r))
                assert len(rows)==len(set(rows))
                groups.append(rows)
            assert sum(map(len,groups))==len(set(sum(groups,[])))
            for mode in MODES:
                yield f"{seed}:{family}:{mode}",family,mode,groups

def reference(family,mode,x):
    tag,left,right=x
    flip=(mode=="visible" and not tag.isalpha()) or (mode=="hidden" and tag=="B")
    if family=="select": return right if flip else left
    if family=="case": return left.lower() if flip else left.upper()
    if family=="concat":return right+":"+left if flip else left+":"+right
    raise ValueError(family)

def shape(row):
    result=[]
    for field in row:
        seq=[]
        for c in field:
            v="L" if c.isalpha() else "D" if c.isdigit() else "P" if not c.isspace() else "S"
            if not seq or seq[-1]!=v:seq.append(v)
        result.append("".join(seq))
    return tuple(result)

def choose(policy,ps,pool,observed):
    seen={shape(x) for x,y in observed}
    def key(x):
        h=digest(x); length=sum(map(len,x))
        if policy in ("hash","full"):return h,x
        if policy=="short":return length,h,x
        c=Counter(execute(p,x) for p in ps)
        d=(max(c.values(),default=0),sum(n*n for n in c.values()))
        new=int(shape(x) in seen)
        if policy=="shape":return new,length,h,x
        if policy=="hybrid":return new,*d,length,h,x
        return *d,length,h,x
    return min(pool,key=key)

def predictions(ps,x,seen,contradicted):
    v=[execute(p,x) for p in ps]
    best=v[0] if v else None
    consensus=best if len(v)>1 and best is not None and all(z==best for z in v) else None
    guarded=consensus if shape(x) in seen and not contradicted else None
    return [best,consensus,guarded],v

def run(path):
    start=time.process_time(); receipt=[]; totals=defaultdict(Counter)
    for task,family,mode,(demo,pool,test) in tasks():
        observed=[(x,reference(family,mode,x)) for x in demo]
        initial=synthesize(observed)[1]
        arms={}
        for policy in ("initial",*POLICIES):
            obs=list(observed);ps=initial;rem=list(pool);bad=False;events=[]
            for _ in range(0 if policy=="initial" else len(pool) if policy=="full" else 2):
                q=choose(policy,ps,rem,obs)
                y=reference(family,mode,q)
                contradiction=not any(execute(p,q)==y for p in ps)
                bad |= contradiction
                rem.remove(q);obs.append((q,y))
                ps=synthesize(obs)[1]
                events.append({"q":q,"y":y,"contradiction":contradiction,"ps":ps})
            seen={shape(x) for x,y in obs}
            preds=[];c=Counter(queries=len(events),shapes=len(seen),contradicted=int(bad),tasks=1)
            for x in test:
                y=reference(family,mode,x)
                row,vs=predictions(ps,x,seen,bad);preds.append(row)
                c["rows"]+=1;c["ceiling"]+=y in vs
                for k,v in zip(("best","consensus","guarded"),row):
                    c[k+("_held" if v is None else "_correct" if v==y else "_wrong")]+=1
            totals[mode+":"+policy].update(c);totals["all:"+policy].update(c)
            arms[policy]={"events":events,"predictions":preds}
        receipt.append({"task":task,"initial":initial,"arms":arms})
    path.write_text(json.dumps(receipt,sort_keys=True,separators=(",",":")))
    return {"counts":{k:dict(v) for k,v in totals.items()},"receipt_sha256":digest(receipt),"cpu_s":time.process_time()-start,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt",type=Path);a=p.parse_args()
    print(json.dumps(run(a.receipt),sort_keys=True,indent=2))
