"""Replay public recorded decision model outputs; no API, no raw text exported."""
import argparse, collections, hashlib, json, math, sqlite3, subprocess, time
from pathlib import Path

PIN="c204bc98c2a0b2a6f5f01ed9d7434fe4cda82fa9"
MODELS=("jev","jev114","decisions","clef-flash","msd1","rune","subq")
POLICIES=("first_unrestricted","one","two","four","adaptive")
GRID=tuple(i/20 for i in range(21))+(1.01,)
RISK=.05
MIN=50
ROOT=Path(__file__).resolve().parents[1]
def read_jsonl(p):
    with p.open() as f:
        for line in f:yield json.loads(line)
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def bind(r,q,codes):
    if r.get("body_sha256")!=q["body_sha256"] or r.get("request_id")!=q["id"] or not r.get("ok"):return None
    try:
        raw=r["raw"]; raw=raw.get("result",raw); a=raw["answers"]
        a=a["evaluation"] if isinstance(a,dict) else a[0]
        chosen=a["choice"];p=a["probabilities"]
        if isinstance(p,list):
            d={x["value"]:x["probability"] for x in p}
            if len(d)!=len(p):return None
            p=d
        if set(p)!=set(codes) or chosen not in p:return None
        if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in p.values()):return None
        total=sum(p.values())
        if not .975<=total<=1.025:return None
        ranked=sorted(p.values(),reverse=True)
        if p[chosen]!=ranked[0]:return None
        return chosen,(ranked[0]-ranked[1])/total
    except (KeyError,TypeError,IndexError,AttributeError):return None
def load(source):
    assert subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    for line in (ROOT/"experiments/x436/source-sha256.txt").read_text().splitlines():
        digest,path=line.split("  ",1)
        assert sha(source/path)==digest, path
    items={}
    for r in read_jsonl(source/"frozen/v1/items.jsonl"):
        cs=[c["code"] for c in r["candidates"] if c["correct"]]
        if len(cs)==1:items[r["key"]]=(r["subset"],cs[0],tuple(c["code"] for c in r["candidates"]))
    assert len(items)==1814
    requests={}
    for q in read_jsonl(source/"frozen/v1/requests.jsonl"):
        if q["item"] in items and q["format"]=="choice" and q["arm"]=="haystack" and q["repeat"]==1 and q["kind"] in ("standard","ref") and not q.get("planted"):
            assert q["id"] not in requests and set(q["state_order"])==set(items[q["item"]][2])
            requests[q["id"]]=q
    assert len(requests)==4*len(items)
    output={};diagnostics={}
    for m in MODELS:
        valid={};conflicts=set();counts=collections.Counter()
        for p in sorted((source/"runs/main"/m).glob("*.jsonl")):
            for r in read_jsonl(p):
                rid=r.get("request_id");q=requests.get(rid)
                if q is None:continue
                counts["recorded_attempts"]+=1
                v=bind(r,q,items[q["item"]][2])
                if v is None:counts["invalid_attempts"]+=1;continue
                if rid in valid and valid[rid]!=v:conflicts.add(rid)
                valid[rid]=v
        byitem={k:[None]*4 for k in items}
        for rid,q in requests.items():
            if rid in valid and rid not in conflicts:byitem[q["item"]][q["ordering"]]=valid[rid]
        counts["conflicting_success_requests"]=len(conflicts)
        counts["valid_orderings"]=sum(v is not None for row in byitem.values() for v in row)
        counts["missing_or_invalid_orderings"]=4*len(items)-counts["valid_orderings"]
        output[m]=byitem;diagnostics[m]=dict(counts)
    return items,output,diagnostics
def evidence(seq,n):
    v=seq[:n]
    if any(x is None for x in v) or len({x[0] for x in v})!=1:return None
    return (v[0][0],min(x[1] for x in v))
def admissible(ev,t):return ev is not None and ev[1]>0 and ev[1]>=t
def action(seq,policy,t):
    ev1,ev2,ev4=(evidence(seq,n) for n in (1,2,4))
    if policy=="first_unrestricted":return (None if ev1 is None else ev1[0],1)
    if policy=="adaptive":
        if ev1 is None:return None,1
        if admissible(ev1,t[0]):return ev1[0],1
        return (ev2[0] if admissible(ev2,t[1]) else None,2)
    n,e={"one":(1,ev1),"two":(2,ev2),"four":(4,ev4)}[policy]
    return (e[0] if admissible(e,t[0]) else None,n)
def independent_action(seq,policy,t):
    if policy=="first_unrestricted":return (seq[0][0] if seq[0] else None,1)
    if policy=="adaptive":
        first=seq[0]
        if first is None:return None,1
        if first[1]>0 and first[1]>=t[0]:return first[0],1
        n,threshold=2,t[1]
    else:n,threshold={"one":1,"two":2,"four":4}[policy],t[0]
    # Separate statement of the required predicate: every used observation
    # must independently endorse a single candidate above the threshold.
    acceptable=[candidate for candidate in {x[0] for x in seq[:n] if x is not None}
                if all(x is not None and x[0]==candidate and x[1]>0 and x[1]>=threshold for x in seq[:n])]
    return (acceptable[0] if len(acceptable)==1 else None,n)
def calibrate(rows,policy):
    # Precompute each margin/consensus outcome in the calibration fold only.
    ev=[(evidence(seq,1),evidence(seq,2),evidence(seq,4),gold) for seq,gold in rows]
    grids=((t,) for t in GRID) if policy!="adaptive" else ((a,b) for a in GRID for b in GRID)
    best=None
    for t in grids:
        accepted=wrong=calls=0
        for e1,e2,e4,gold in ev:
            if policy=="adaptive":
                calls+=1
                if e1 is None:continue
                if admissible(e1,t[0]):pick=e1[0]
                else:
                    calls+=1;pick=e2[0] if admissible(e2,t[1]) else None
            else:
                n,e={"one":(1,e1),"two":(2,e2),"four":(4,e4)}[policy];calls+=n
                pick=e[0] if admissible(e,t[0]) else None
            if pick is not None:accepted+=1;wrong+=pick!=gold
        if accepted<MIN or wrong>RISK*accepted:continue
        # Coverage first; fewer requested calls; fewer mistakes; stricter thresholds.
        key=(accepted,-calls,-wrong,t)
        if best is None or key>best[0]:best=(key,t,accepted,wrong,calls)
    if best is None:return ((1.01,1.01) if policy=="adaptive" else (1.01,)),None
    return best[1],dict(accepted=best[2],wrong=best[3],calls=best[4],n=len(rows))
def audit_counts(trace,summary):
    db=sqlite3.connect(":memory:");db.execute("CREATE TABLE t(model,subset,policy,accepted,wrong,calls)")
    db.executemany("INSERT INTO t VALUES(?,?,?,?,?,?)",trace)
    found={tuple(r[:3]):tuple(r[3:]) for r in db.execute("SELECT model,subset,policy,count(*),sum(accepted),sum(wrong),sum(calls) FROM t GROUP BY 1,2,3")}
    expected={(x["model"],x["subset"],x["policy"]):(x["n"],x["accepted"],x["wrong"],x["calls"]) for x in summary}
    if found!=expected:raise ValueError("independent SQL aggregation drift")
    db.close()
def evaluate(items,data):
    domains=sorted({x[0] for x in items.values()})
    summary=[];trace=[]
    for m in MODELS:
        for domain in domains:
            cal=[(data[m][k],gold) for k,(subset,gold,_) in items.items() if subset!=domain]
            test=[k for k,(subset,_,_) in items.items() if subset==domain]
            for policy in POLICIES:
                t,check=((),None) if policy=="first_unrestricted" else calibrate(cal,policy)
                n=len(test);accepted=wrong=calls=0
                for k in test:
                    a,c=action(data[m][k],policy,t)
                    if (a,c)!=independent_action(data[m][k],policy,t):raise ValueError("policy correspondence")
                    w=int(a is not None and a!=items[k][1]);acc=int(a is not None)
                    trace.append((m,domain,policy,acc,w,c));accepted+=acc;wrong+=w;calls+=c
                summary.append(dict(model=m,subset=domain,policy=policy,thresholds=t,calibration=check,n=n,accepted=accepted,wrong=wrong,calls=calls))
    audit_counts(trace,summary)
    return summary,trace
def controls():
    q=dict(id="q",body_sha256="a");codes=("a","b","c","d")
    def receipt(probs=None):
        return dict(request_id="q",body_sha256="a",ok=True,raw={"answers":{"evaluation":{"choice":"a","probabilities":probs or {"a":.7,"b":.2,"c":.1,"d":0}}}})
    r=receipt();assert bind(r,q,codes) is not None
    bad=[dict(r,body_sha256="x"),dict(r,request_id="x"),dict(r,ok=False),receipt({"a":.7,"b":.3,"c":0}),
         receipt({"a":float("nan"),"b":.2,"c":.1,"d":0}),receipt({"a":.4,"b":.5,"c":.1,"d":0}),
         receipt([{"value":x,"probability":.25} for x in ("a","a","b","c","d")])]
    assert all(bind(x,q,codes) is None for x in bad)
    s=[("a",.9),("b",.9),("a",.9),("a",.9)]
    assert action(s,"four",(.0,))==(None,4) and action(s,"two",(.0,))==(None,2)
    assert action([None,("a",.9),None,None],"adaptive",(.0,.0))==(None,1)
    return len(bad)+3
def main():
    ap=argparse.ArgumentParser();ap.add_argument("source",type=Path);ap.add_argument("out",type=Path);a=ap.parse_args()
    start=time.perf_counter();cpu=time.process_time()
    items,data,diagnostics=load(a.source)
    rows,trace=evaluate(items,data);assert len(rows)==210 and len(trace)==1814*7*5
    bad=[dict(x) for x in rows];bad[0]["wrong"]+=1
    try:audit_counts(trace,bad)
    except ValueError:pass
    else:raise AssertionError("corrupted counts accepted")
    metrics=dict(source_pin=PIN,items=len(items),domains=sorted({x[0] for x in items.values()}),models=7,folds=42,rows=len(rows),
        scored_policies=len(trace),controls=controls()+1,diagnostics=diagnostics,wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"folds.json").write_text(json.dumps(rows,indent=2)+"\n")
    (a.out/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
    print(json.dumps(metrics))
if __name__=="__main__":main()
