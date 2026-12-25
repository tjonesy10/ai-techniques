"""X54: fixed-batch decision policy; no target label in allocation."""
import argparse, base64, gzip, hashlib, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"agnews_cascade"))
import evaluate as x53
CUTS=[.25,.5,1,1.5,2,3]
EXPECTED={"cheap":"55e754a77edc813b8788d33a4d512448308178ed46bcab9a2b1fa0f248a348f7","rich":"3a068bbff1538d7d76f7ad1b290e3cc0872da9861f562e3dc2ae1279ea2e24c6","dev":"f8324408630a34d32efff94b75e2f41aea8d5568fa0dbe2aeae7950171b911f4"}
def b(m):return int(np.searchsorted(CUTS,m,side="right"))
def readrows(path):
    return [json.loads(a) for a in gzip.decompress(base64.b64decode(path.read_bytes())).splitlines()]
def freeze(out):
    meta=json.loads((out/"frozen.json").read_text())
    for k in ("cheap","rich"):assert x53.sha(out/f"{k}.npz")==EXPECTED[k]==meta["fit"][k]["sha256"]
    dev=readrows(out/"dev.jsonl.gz.b64")
    assert hashlib.sha256(gzip.decompress(base64.b64decode((out/"dev.jsonl.gz.b64").read_bytes()))).hexdigest()==EXPECTED["dev"]
    counts=np.zeros((7,4),int);gains=counts.copy()
    for _,gold,c,r,m in dev:
        counts[b(m),c]+=1;gains[b(m),c]+=int(r==gold)-int(c==gold)
    glob=float(gains.sum()/counts.sum())
    bins=(gains.sum(1)+20*glob)/(counts.sum(1)+20)
    classbin=(gains+20*bins[:,None])/(counts+20)
    table={"dev_sha":EXPECTED["dev"],"cuts":CUTS,"global":glob,"counts":counts.tolist(),"gains":gains.tolist(),"bins":bins.tolist(),"classbin":classbin.tolist(),"weights":{k:EXPECTED[k] for k in ("cheap","rich")}}
    x53.save_json(out/"allocator.json",table)
def select(x,y):
    _,_,seen=x53.split(x,y);ids=[]
    for c in range(4):
        chosen=[]
        for i in sorted(np.flatnonzero(y==c),key=lambda i:x53.h(f"54:{i}")):
            n=x53.norm(x[i])
            if n in seen:continue
            seen.add(n);chosen.append(int(i))
            if len(chosen)==2048:break
        assert len(chosen)==2048
        ids+=chosen
    return sorted(ids,key=lambda i:x53.h(f"54:batch:{i}"))
def mask_for(policy,ids,cp,margin,table,budget):
    mask=np.zeros(len(ids),dtype=bool)
    if policy=="random":key=lambda j:x53.h(f"54:random:{ids[j]}")
    elif policy=="margin":key=lambda j:(margin[j],ids[j])
    elif policy=="bin":key=lambda j:(-table["bins"][b(margin[j])],margin[j],ids[j])
    elif policy=="classbin":key=lambda j:(-table["classbin"][b(margin[j])][int(cp[j])],margin[j],ids[j])
    else:raise ValueError(policy)
    for start in range(0,len(ids),256):
        win=sorted(range(start,start+256),key=key)[:budget];mask[win]=True
    return mask
def partial(policy,xx,ids,cw,rw,table,budget):
    if policy=="rich":return x53.predict("rich",xx,rw)[0],None
    p,m=x53.predict("cheap",xx,cw)
    if policy=="cheap":return p,None
    mask=mask_for(policy,ids,p,m,table,budget)
    p[mask]=x53.predict("rich",[x for x,w in zip(xx,mask) if w],rw)[0]
    return p,mask
def stats(p,g,cp,rp,mask):
    return {"correct":int((p==g).sum()),"by_class":[int(((p==g)&(g==c)).sum()) for c in range(4)],"worst_batch_correct":min(int((p[s:s+256]==g[s:s+256]).sum()) for s in range(0,len(g),256)),"rich_calls":int(mask.sum()),"helpful":int((mask&(cp!=g)&(rp==g)).sum()),"harmful":int((mask&(cp==g)&(rp!=g)).sum())}
def run(source,out):
    assert x53.sha(source)==x53.TRAIN_HASH
    table=json.loads((out/"allocator.json").read_text())
    for k in ("cheap","rich"):assert x53.sha(out/f"{k}.npz")==table["weights"][k]==EXPECTED[k]
    x,y=x53.dataset(source);ids=select(x,y);g=y[ids]
    cw,rw=[x53.getweights(out,k) for k in ("cheap","rich")]
    report={"source_sha":x53.TRAIN_HASH,"allocator_sha":x53.sha(out/"allocator.json"),"n":len(ids),"mix":{}}
    for mix in ("clean","typo"):
        xx=[x[i] if mix=="clean" else x53.typo(x[i],i) for i in ids]
        cp,margin=x53.predict("cheap",xx,cw);rp,_=x53.predict("rich",xx,rw)
        actual={"cheap":cp,"rich":rp};masks={"cheap":np.zeros(len(g),bool),"rich":np.ones(len(g),bool)}
        budgets={"cheap":0,"rich":256}
        for budget in (64,128):
            for policy in ("random","margin","bin","classbin"):
                name=f"{policy}-{budget}";budgets[name]=budget
                masks[name]=mask_for(policy,ids,cp,margin,table,budget);actual[name]=np.where(masks[name],rp,cp)
            name=f"oracle-{budget}";mask=np.zeros(len(g),bool)
            gain=(rp==g).astype(int)-(cp==g).astype(int)
            for start in range(0,len(ids),256):
                mask[sorted(range(start,start+256),key=lambda j:(-gain[j],ids[j]))[:budget]]=True
            masks[name]=mask;actual[name]=np.where(mask,rp,cp)
        times={name:[] for name in budgets};names=list(budgets)
        for repeat in range(3):
            for name in names[repeat:]+names[:repeat]:
                start=time.perf_counter();p,mask=partial(name.split("-")[0],xx,ids,cw,rw,table,budgets[name]);times[name].append(time.perf_counter()-start)
                assert np.array_equal(p,actual[name])
                if mask is not None:assert np.array_equal(mask,masks[name])
        result={name:stats(p,g,cp,rp,masks[name]) for name,p in actual.items()}
        for name,ts in times.items():result[name].update(seconds=ts,median_seconds=float(np.median(ts)))
        route_names=list(masks)
        rows=[[i,int(g[j]),int(cp[j]),int(rp[j]),float(margin[j]),sum(int(masks[n][j])<<k for k,n in enumerate(route_names))] for j,i in enumerate(ids)]
        rawsha=x53.write_rows(out/f"{mix}.jsonl.gz.b64",rows)
        report["mix"][mix]={"routes":route_names,"receipt_sha":rawsha,"stats":result}
    x53.save_json(out/"report.json",report)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["freeze","run"]);p.add_argument("source");p.add_argument("out")
    a=p.parse_args();out=Path(a.out)
    if a.mode=="freeze":freeze(out)
    else:run(a.source,out)
