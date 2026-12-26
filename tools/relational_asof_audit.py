"""Independent raw traversal, split/metric checks, and adversarial controls. Receipts local only."""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import math
import statistics
import sqlite3
from collections import defaultdict
from pathlib import Path

def digest(s):return hashlib.sha256(s.encode()).hexdigest()

def raw(root):
    import pyarrow.parquet as pq
    tables=[pq.read_table(root/(name+".parquet")).to_pylist() for name in ("qualifying","races","drivers","constructors")]
    q,r,d,k=tables
    constructors={x["constructorId"] for x in k}
    assert len(constructors)==len(k)
    assert len({x["qualifyId"] for x in q})==len(q)
    assert len({(x["raceId"],x["driverId"]) for x in q})==len(q)
    races={x["raceId"]:x["date"].date() for x in r}
    drivers={x["driverId"]:x["dob"].date() if x["dob"] is not None else None for x in d}
    assert len(races)==len(r) and len(drivers)==len(d)
    for row in q:
        assert row["qualifyId"]>=0 and row["constructorId"] in constructors and row["constructorId"]>=0 and row["position"]>0
        assert row["driverId"] in drivers and row["raceId"] in races
        assert row["date"].date()+dt.timedelta(days=1)==races[row["raceId"]]
    return q,drivers

def enumerate_rows(q,drivers,grid):
    rows=[]
    for t in grid:
        past=[x for x in q if t-dt.timedelta(days=365)<=x["date"].date()<t]
        horizon=[x for x in q if t<=x["date"].date()<t+dt.timedelta(days=30)]
        by_driver=defaultdict(list)
        for x in past:by_driver[x["driverId"]].append(x)
        for driver,history in sorted(by_driver.items()):
            last=max(history,key=lambda x:(x["date"],x["qualifyId"]))
            ctr=last["constructorId"]
            peer=[x["position"] for x in past if x["constructorId"]==ctr and x["driverId"]!=driver]
            joint=[x["position"] for x in history if x["constructorId"]==ctr]
            recent=[x["position"] for x in history if x["date"].date()>=t-dt.timedelta(days=90)]
            positions=[x["position"] for x in history]
            frac=lambda vals:sum(v<=3 for v in vals)/len(vals) if vals else 0
            dob=drivers[driver]
            x=[math.sin(math.pi*t.month/6),math.cos(math.pi*t.month/6),(t-dob).days/365.25 if dob is not None else 0,int(dob is None),
               len(positions),statistics.mean(positions),min(positions),frac(positions),(t-last["date"].date()).days,
               len(recent),frac(recent),len(peer),statistics.mean(peer) if peer else 0,frac(peer),len(joint),frac(joint)]
            rows.append(dict(key=f"{t.isoformat()}:{driver}",day=t.toordinal(),x=x,
                             y=int(any(v["driverId"]==driver and v["position"]<=3 for v in horizon))))
    return rows

def metrics(y,p):
    assert len(p)==len(y) and all(math.isfinite(v) and 0<=v<=1 for v in p)
    pos=[v for z,v in zip(y,p) if z];neg=[v for z,v in zip(y,p) if not z]
    auc=sum((a>b)+0.5*(a==b) for a in pos for b in neg)/(len(pos)*len(neg))
    counts=defaultdict(lambda:[0,0])
    for z,v in zip(y,p):counts[v][z]+=1
    tp=fp=ap=0
    for v in sorted(counts,reverse=True):
        n,t=counts[v];tp+=t;fp+=n;ap+=t/(len(pos))*tp/(tp+fp)
    acc=sum((v>=.5)==bool(z) for z,v in zip(y,p))/len(y)
    bal=(sum(v>=.5 for v in pos)/len(pos)+sum(v<.5 for v in neg)/len(neg))/2
    log=-statistics.mean(math.log(min(1-1e-15,max(1e-15,v))) if z else math.log(1-min(1-1e-15,max(1e-15,v))) for z,v in zip(y,p))
    return dict(auc=auc,ap=ap,accuracy=acc,balanced_accuracy=bal,brier=statistics.mean((v-z)**2 for z,v in zip(y,p)),logloss=log)

def verify_rows(actual,expected):
    assert len(actual)==len(expected)
    for a,e in zip(actual,expected):
        assert (a["key"],a["day"],a["y"])==(e["key"],e["day"],e["y"])
        assert len(a["x"])==len(e["x"]) and all(math.isclose(v,w,rel_tol=1e-12,abs_tol=1e-12) for v,w in zip(a["x"],e["x"]))

def verify_cases(cases,rows):
    train=[r["key"] for r in rows if r["day"]+30<=dt.date(2005,1,1).toordinal()]
    test=sorted([r["key"] for r in rows if dt.date(2005,1,1).toordinal()<=r["day"] and r["day"]+30<=dt.date(2010,1,1).toordinal()],key=lambda k:(digest("X104-test:"+k),k))[:256]
    label={r["key"]:r["y"] for r in rows}
    y=[label[k] for k in test]
    expected={(s,b,r,a) for s in (1040,1041,1042) for b in (128,256) for r in ("static","onehop","joint") for a in ("historical","logistic","extra_trees","hist_gb","tabicl")}
    seen=set()
    for c in cases:
        key=(c["seed"],c["budget"],c["representation"],c["arm"])
        assert key in expected and key not in seen
        seen.add(key)
        order=sorted(train,key=lambda k:(digest(f"X104-support:{c['seed']}:"+k),k))
        assert c["support"]==order[:c["budget"]] and c["test"]==test and not set(c["support"])&set(test)
        if c["arm"]=="historical":
            if c["representation"]=="static":wanted=[statistics.mean(label[k] for k in c["support"])]*len(test)
            else:
                lookup={r["key"]:r["x"][7] for r in rows};wanted=[lookup[k] for k in test]
            assert all(math.isclose(v,w,abs_tol=1e-12) for v,w in zip(c["p"],wanted))
        m=metrics(y,c["p"])
        assert set(m)==set(c["metrics"])
        assert all(math.isclose(v,c["metrics"][k],abs_tol=1e-10) for k,v in m.items())
    assert seen==expected

def controls(actual,expected,cases):
    from copy import deepcopy
    from tools.relational_asof import db,extract
    rejected=[]
    def reject(name,fn):
        try:fn()
        except (AssertionError,ValueError,sqlite3.IntegrityError):
            rejected.append(name);return
        raise AssertionError(name+" accepted")
    bad=deepcopy(actual);bad[0]["x"][7]+=.2;reject("feature",lambda:verify_rows(bad,expected))
    bad=deepcopy(actual);bad[0]["y"]^=1;reject("label",lambda:verify_rows(bad,expected))
    bad=deepcopy(actual);bad[0]["x"][4]+=1;reject("future_in_history",lambda:verify_rows(bad,expected))
    bad=deepcopy(cases);bad[0]["p"][0]=1.1;reject("probability",lambda:verify_cases(bad,expected))
    bad=deepcopy(cases);bad[0]["support"][0]=bad[0]["test"][0];reject("support",lambda:verify_cases(bad,expected))
    reject("missing_context",lambda:verify_cases(cases[:-1],expected))
    day=dt.date(2000,1,1).toordinal()
    days=[day-4,day-3,day-2,day-1]
    # Each driver and constructor has equal top-three fractions; subject A's joint fraction differs.
    r=[(i+1,d+1) for i,d in enumerate(days)];d=[(1,None),(2,None)];k=[(1,),(2,)]
    def fixture(invert):
        q=[]
        for i,dd in enumerate(days):
            ctor=1 if i>=2 else 2
            a=1 if (i>=2)^invert else 5
            q.extend([(2*i+1,i+1,1,ctor,a,dd),(2*i+2,i+1,2,ctor,6-a,dd)])
        return q
    a=extract(db(fixture(False),r,d,k),[day]);b=extract(db(fixture(True),r,d,k),[day])
    assert a[0]["x"][7]==b[0]["x"][7]==.5 and a[0]["x"][15]!=b[0]["x"][15]
    # A future result changes label but never eligibility / historical features.
    future=fixture(True)+[(99,99,1,1,1,day+1)]
    f=extract(db(future,r+[(99,day+2)],d,k),[day])
    assert [x["key"] for x in f]==[x["key"] for x in b]
    assert f[0]["x"]==b[0]["x"] and f[0]["y"]!=b[0]["y"]
    reject("duplicate_fk_key",lambda:db(fixture(False),r+[(1,day-4)],d,k))
    return rejected

def run(root,receipt,out):
    rawdata=gzip.decompress(receipt.read_bytes());actual=json.loads(rawdata)
    q,drivers=raw(root)
    grid=[dt.date(y,m,1) for y in range(1997,2010) for m in range(1,13)]
    expected=enumerate_rows(q,drivers,grid)
    verify_rows(actual["rows"],expected);verify_cases(actual["cases"],expected)
    rejected=controls(actual["rows"],expected,actual["cases"])
    summary=dict(rows=len(expected),features=len(expected)*16,contexts=len(actual["cases"]),probabilities=sum(len(c["p"]) for c in actual["cases"]),
                 controls=rejected,synthetic_joint=True,synthetic_future_invariance=True,
                 source_qualifying_rows=len(q),train_rows=sum(r["day"]+30<=dt.date(2005,1,1).toordinal() for r in expected),
                 test_pool_rows=sum(dt.date(2005,1,1).toordinal()<=r["day"] and r["day"]+30<=dt.date(2010,1,1).toordinal() for r in expected),
                 receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest())
    out.write_text(json.dumps(summary,indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("assets","receipt","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.assets,a.receipt,a.out)
