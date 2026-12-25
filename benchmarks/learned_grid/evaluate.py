import json,pickle,hashlib,sys,time,tempfile,gzip
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
import numpy as np
from benchmarks.learned_grid import search as s
from runtime import compute_credit as credit,typed_portfolio as rt

def dump(p,obj):
    Path(p).write_text(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
def digest(b):return hashlib.sha256(b).hexdigest()

def fit(folder):
    seen=set();begin=time.perf_counter()
    train=s.maps(5800,240,(.12,.22,.32),seen);dev=s.maps(5801,80,(.12,.22,.32),seen)
    x=[];y=[]
    for m in train:
        d=s.distances(m["goal"],set(m["blocked"]))
        cells=sorted(d)
        x.append(s.features(cells,m["goal"],set(m["blocked"])))
        y.extend(d[c] for c in cells)
    feat=np.concatenate(x);setup=time.perf_counter()-begin;begin=time.perf_counter()
    model=RandomForestRegressor(n_estimators=24,max_depth=10,min_samples_leaf=3,n_jobs=1,random_state=58)
    model.fit(feat,y);fit_s=time.perf_counter()-begin
    raw=pickle.dumps(model,protocol=5);(folder/"model.pkl").write_bytes(raw)
    devstats={}
    for pol in s.POLICIES:
        res=[s.solve(m,pol,model) for m in dev]
        devstats[pol]={"valid":sum(r["path"] is not None for r in res),"fallback":sum(r["fallback"] for r in res),
                       "expanded":sum(r["expanded"] for r in res)}
    meta={"train_maps":len(train),"dev_maps":len(dev),"seen":sorted(seen),"train_rows":len(y),
          "model_sha":digest(raw),"model_bytes":len(raw),"gzip_bytes":len(gzip.compress(raw,mtime=0)),
          "setup_seconds":setup,"fit_seconds":fit_s,"dev":devstats}
    dump(folder/"fit.json",meta)

def runtime(maps,model,sha):
    tasks=[]
    for n,m in enumerate(maps):
        blocked=set(m["blocked"])
        edges=[[x,y] for x in range(100) if x not in blocked for y in s.neighbors(x,blocked)]
        inp={"edges":edges,"start":m["start"],"end":m["goal"],"model_sha":sha,"blocked":m["blocked"]}
        tasks.append(rt.Task(f"t{n:02}","A" if n%2==0 else "B","path",inp))
    def callback(payload,units):
        p=json.loads(payload);i=p["inputs"]
        if i["model_sha"]!=sha or units!=2 or p["adapter"]!="cheap":raise ValueError("model binding")
        m={"start":i["start"],"goal":i["end"],"blocked":i["blocked"]}
        # Even a partial path goes to the semantic gate as a proposal.
        ans=s.solve(m,"learned-greedy",model)["proposal"]
        return rt.canonical({"payload":p,"answer":ans})
    with tempfile.TemporaryDirectory() as d:
        path=str(Path(d)/"run.db");rt.setup(path,(100,65,65),tasks)
        rows=[]
        for n,t in enumerate(tasks):
            row={"task":t.id,"stages":[],"rotated":False}
            for stage in ("cheap","exact"):
                art=credit.submit(path,rt.job(t,stage),work_fn=callback if stage=="cheap" else rt.propose)
                step={"stage":stage,"receipt":art};row["stages"].append(step)
                if art["state"]=="held":break
                if n%4==0 and stage=="cheap":
                    rt.rotate(path,t);row["rotated"]=True
                dec=rt.release(path,t,stage);step["decision"]=dec
                if dec["state"]=="released":
                    row["replay"]=rt.release(path,t,stage);break
                if dec["state"]!="invalid" or stage=="exact":break
            rows.append(row)
        return {"rows":rows,"snapshot":rt.snapshot(path)}

def test(folder):
    meta=json.loads((folder/"fit.json").read_text());raw=(folder/"model.pkl").read_bytes()
    assert digest(raw)==meta["model_sha"]
    model=pickle.loads(raw) # locally trained and hash-checked only
    seen=set(meta["seen"]);mixes=[]
    for seed,density in ((5802,.12),(5803,.32)):
        maps=s.maps(seed,120,(density,),seen);records=[]
        for policy in s.POLICIES:
            times=[];first=None
            for _ in range(3):
                t=time.perf_counter();res=[s.solve(m,policy,model) for m in maps];times.append(time.perf_counter()-t)
                if first is None:first=res
                else:assert first==res
            records.append({"policy":policy,"rows":first,"times":times})
        mixes.append({"seed":seed,"maps":maps,"policies":records})
    t=time.perf_counter()
    integ=runtime([m for mix in mixes for m in mix["maps"][:12]],model,meta["model_sha"])
    integ["elapsed_seconds"]=time.perf_counter()-t
    dump(folder/"report.json",{"fit":meta,"mixes":mixes,"runtime":integ})

if __name__=="__main__":
    folder=Path(sys.argv[2]);folder.mkdir(parents=True,exist_ok=True)
    {"fit":fit,"test":test}[sys.argv[1]](folder)
