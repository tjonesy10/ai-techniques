"""X104 candidate: exact SQLite relational features, then matched CPU predictors."""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import math
import resource
import sqlite3
import time
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score
from tools.tabular_context_cpu import check_assets, metric, model, sha

SEEDS=(1040,1041,1042)
BUDGETS=(128,256)
REPS={"static":4,"onehop":11,"joint":16}
ARMS=("historical","logistic","extra_trees","hist_gb","tabicl")
CUTOFF=dt.date(2005,1,1).toordinal()
END=dt.date(2010,1,1).toordinal()

def dates():
    return [dt.date(y,m,1).toordinal() for y in range(1997,2010) for m in range(1,13)]

def ordinal(x):
    return x.date().toordinal() if x is not None else None

def source(root):
    import pyarrow.parquet as pq
    q=pq.read_table(root/"qualifying.parquet").to_pylist()
    r=pq.read_table(root/"races.parquet").to_pylist()
    d=pq.read_table(root/"drivers.parquet").to_pylist()
    k=pq.read_table(root/"constructors.parquet").to_pylist()
    return ([(x["qualifyId"],x["raceId"],x["driverId"],x["constructorId"],x["position"],ordinal(x["date"])) for x in q],
            [(x["raceId"],ordinal(x["date"])) for x in r],
            [(x["driverId"],ordinal(x["dob"])) for x in d], [(x["constructorId"],) for x in k])

def db(q,r,d,k):
    c=sqlite3.connect(":memory:")
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""
    CREATE TABLE races(id INTEGER PRIMARY KEY CHECK(id>=0), day INTEGER NOT NULL);
    CREATE TABLE drivers(id INTEGER PRIMARY KEY CHECK(id>=0), dob INTEGER);
    CREATE TABLE constructors(id INTEGER PRIMARY KEY CHECK(id>=0));
    CREATE TABLE q(id INTEGER PRIMARY KEY CHECK(id>=0), race INTEGER NOT NULL REFERENCES races(id),
      driver INTEGER NOT NULL REFERENCES drivers(id), ctor INTEGER NOT NULL REFERENCES constructors(id) CHECK(ctor>=0),
      pos INTEGER NOT NULL CHECK(pos>0), day INTEGER NOT NULL, UNIQUE(race,driver));
    CREATE INDEX by_driver_day ON q(driver,day);
    CREATE INDEX by_ctor_day ON q(ctor,day);
    CREATE INDEX by_day ON q(day);
    """)
    if any(x[0] is None for rows in (q,r,d,k) for x in rows):raise ValueError("null primary key")
    c.executemany("INSERT INTO races VALUES (?,?)",r)
    c.executemany("INSERT INTO drivers VALUES (?,?)",d)
    c.executemany("INSERT INTO constructors VALUES (?)",k)
    c.executemany("INSERT INTO q VALUES (?,?,?,?,?,?)",q)
    if c.execute("SELECT count(*) FROM q JOIN races ON race=races.id WHERE races.day-q.day!=1").fetchone()[0]:
        raise ValueError("qualifying/race date offset is not one day")
    return c

def extract(c,grid):
    rows=[]
    for t in grid:
        month=dt.date.fromordinal(t).month
        for driver,dob in c.execute("""SELECT DISTINCT q.driver,drivers.dob FROM q JOIN drivers ON q.driver=drivers.id
            WHERE q.day>=? AND q.day<? ORDER BY q.driver""",(t-365,t)):
            # Past-year driver and last known constructor, plus recent driver counts.
            n,mean,best,top,last,n90,top90=c.execute("""SELECT count(*),avg(pos),min(pos),avg(pos<=3),max(day),
              sum(day>=?),sum(day>=? AND pos<=3) FROM q WHERE driver=? AND day>=? AND day<?""",
                (t-90,t-90,driver,t-365,t)).fetchone()
            ctor=c.execute("SELECT ctor FROM q WHERE driver=? AND day>=? AND day<? ORDER BY day DESC,id DESC LIMIT 1",
                          (driver,t-365,t)).fetchone()[0]
            on,om,ot=c.execute("SELECT count(*),coalesce(avg(pos),0),coalesce(avg(pos<=3),0) FROM q WHERE ctor=? AND driver!=? AND day>=? AND day<?",
                              (ctor,driver,t-365,t)).fetchone()
            jn,jt=c.execute("SELECT count(*),avg(pos<=3) FROM q WHERE ctor=? AND driver=? AND day>=? AND day<?",
                           (ctor,driver,t-365,t)).fetchone()
            y=c.execute("SELECT EXISTS(SELECT 1 FROM q WHERE driver=? AND day>=? AND day<? AND pos<=3)",(driver,t,t+30)).fetchone()[0]
            x=[math.sin(2*math.pi*month/12),math.cos(2*math.pi*month/12),(t-dob)/365.25 if dob is not None else 0,int(dob is None),
                n,mean,best,top,t-last,n90,top90/n90 if n90 else 0,on,om,ot,jn,jt]
            key=f"{dt.date.fromordinal(t).isoformat()}:{driver}"
            rows.append(dict(key=key,day=t,x=x,y=y))
    return rows

def splits(rows):
    train=[i for i,r in enumerate(rows) if r["day"]+30<=CUTOFF]
    test=[i for i,r in enumerate(rows) if r["day"]>=CUTOFF and r["day"]+30<=END]
    test=sorted(test,key=lambda i:(sha("X104-test:"+rows[i]["key"]),rows[i]["key"]))[:256]
    return train,test

def run(root,modelroot,manifest,out,timing):
    import torch
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    start=time.perf_counter();check_assets(root,manifest)
    a=Path(__file__).resolve().parents[1]/"runs/X103-heldout-001/assets.json"
    # X103 manifest also contains external datasets; check checkpoint bytes exactly without those assets.
    ck=next(x for x in json.loads(a.read_text())["assets"] if x["file"].endswith(".ckpt"))
    mpath=modelroot/ck["file"]
    if mpath.stat().st_size!=ck["size"] or hashlib.sha256(mpath.read_bytes()).hexdigest()!=ck["sha256"]:raise ValueError("checkpoint mismatch")
    c=db(*source(root));setup=time.perf_counter()-start
    t=time.perf_counter();rows=extract(c,dates());extraction=time.perf_counter()-t
    X=np.array([r["x"] for r in rows],dtype=float);y=np.array([r["y"] for r in rows],dtype=int)
    if not np.isfinite(X).all():raise ValueError("nonfinite features")
    train,test=splits(rows)
    if len(test)!=256 or len(train)<256 or len(set(y[test]))!=2:raise ValueError("split too small")
    cases=[];rates=[]
    for seed in SEEDS:
        order=sorted(train,key=lambda i:(sha(f"X104-support:{seed}:"+rows[i]["key"]),rows[i]["key"]))
        for b in BUDGETS:
            s=order[:b]
            if len(set(y[s]))!=2:raise ValueError("support class absent")
            for rep,n in REPS.items():
                sx=X[s,:n];tx=X[test,:n];sy=y[s];ty=y[test]
                for arm in ARMS:
                    t=time.perf_counter()
                    est=None if arm=="historical" else model(arm,seed,modelroot)
                    if est is not None:est.fit(sx,sy)
                    fit=time.perf_counter()-t
                    def infer():
                        if est is None:return np.full(len(test),sy.mean()) if rep=="static" else tx[:,7].copy()
                        return np.asarray(est.predict_proba(tx)[:,1],dtype=float)
                    t=time.perf_counter();p=infer();cold=time.perf_counter()-t
                    t=time.perf_counter();w=infer();warm=time.perf_counter()-t
                    if not np.allclose(p,w,atol=1e-7,rtol=0) or not np.isfinite(p).all() or not ((p>=0)&(p<=1)).all():raise ValueError("probability")
                    m=metric(ty,p);m["ap"]=float(average_precision_score(ty,p))
                    cases.append(dict(seed=seed,budget=b,representation=rep,arm=arm,support=[rows[i]["key"] for i in s],
                         test=[rows[i]["key"] for i in test],p=p.tolist(),metrics=m))
                    rates.append(dict(seed=seed,budget=b,representation=rep,arm=arm,fit=fit,cold=cold,warm=warm,
                         peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,support_bytes=sx.nbytes+sy.nbytes))
                    del est
    out.write_bytes(gzip.compress(json.dumps(dict(rows=rows,cases=cases),sort_keys=True,separators=(",",":")).encode(),mtime=0))
    timing.write_text(json.dumps(dict(setup=setup,extraction=extraction,rates=rates),indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("assets","modelroot","manifest","out","timing"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.assets,a.modelroot,a.manifest,a.out,a.timing)
