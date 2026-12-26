"""Frozen horizon comparison on three author-provided text-trajectory cohorts."""
import json,sys,time,resource,hashlib
from pathlib import Path
from tools.x268_patchworld_maze import read,parse,D,add,MANIFEST

SPLITS={"test":("91bd18cdc86d4f0ff20d66c8429d9862ded834874a25bd9aea4aca94351171f3",200,200,"locked_test"),
"val_repair":("96f43ec2a282d8a1c2b791c83b0a6e317f044f0f332bd584f4ec0cdfa9284516",40,20,"val_repair"),
"val_select":("2a51dd30ec287f0762c21a8929f236edb6e2edcda0d758d4c25be197c787eacc",20,20,"val_select")}
MODES={"current":1,"four":4,"all":None}

def source(folder):
    m=json.loads(read(folder/"task_manifest.json",MANIFEST))
    keys=sum((m["splits"][k] for k in ("train","val_repair","val_select","locked_test")),[])
    assert len(keys)==len(set(keys))==272
    ti=m["task_identities"]
    assert len({ti[str(k)]["layout_sha256"] for k in keys})==272
    for split,(sha,n,nt,manifest_key) in SPLITS.items():
        rows=[json.loads(l) for l in read(folder/(split+".jsonl"),sha).splitlines()]
        assert len(rows)==n and len({r["task_idx"] for r in rows})==nt
        assert {r["task_idx"] for r in rows}==set(m["splits"][manifest_key])
        assert len({r["trajectory_id"] for r in rows})==n
        for r in rows:
            ident=ti[str(r["task_idx"])]
            assert r["task_id"]==ident["task_id"] and r["layout_sha256"]==ident["layout_sha256"] and r["split"]==split
            yield split,r

def predict(folder,mode):
    result=[]
    for split,r in source(folder):
        history=[];prev=None
        for i,t in enumerate(r["transitions"]):
            g,p,w=parse(t["observation"])
            if i and (g,p,w)!=prev:raise ValueError("chain")
            facts={p:False,**{add(p,d):a in w for a,d in D.items()}}
            history.append(facts)
            if MODES[mode]:history=history[-MODES[mode]:]
            cells={}
            for j,obs in enumerate(history,start=i+1-len(history)):
                for cell,v in obs.items():
                    if cell in cells and cells[cell][0]!=v:raise ValueError("conflict")
                    cells[cell]=(v,j)
            a=t["action"].removeprefix("move ")
            q=p if a in w else add(p,D[a]);done=q==g
            result.append(dict(split=split,trajectory=r["trajectory_id"],step=i,pos=q,done=done,
              walls={} if done else {a:cells.get(add(q,d)) for a,d in D.items()},entries=len(cells)))
            prev=parse(t["next_observation"])
    return result

if __name__=="__main__":
    start=time.process_time();rows=predict(Path(sys.argv[1]),sys.argv[2]);raw=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
    Path(sys.argv[3]).write_bytes(raw)
    print(json.dumps(dict(rows=len(rows),cpu_s=time.process_time()-start,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,sha256=hashlib.sha256(raw).hexdigest())))
