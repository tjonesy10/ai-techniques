"""Synthetic airline cancellation eligibility only, not authority to act."""
from __future__ import annotations
import argparse,collections,datetime as dt,hashlib,json,time
from dataclasses import dataclass,replace
from pathlib import Path

PIN="9daa383b5fe51615248e320759c86a9e100ba5fa"
POLICY="8098be7db3f47de943fad39d1e057ede6cc6cd04"
DB="1af9fea6e03ca7ca15a22bb3fcaf3e351393e3fc9070b6777947da8996f7531b"
NOW=dt.datetime(2024,5,15,15)
REASONS=("plan","airline","health","weather","other")
STATUSES=frozenset(("flying","landed","cancelled","available","on time","delayed"))
ARMS=("full","blind","snapshot","certificate")
MIXES=("A","B")
def sha(x):return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def blob(x):return hashlib.sha1(f"blob {len(x)}\0".encode()+x).hexdigest()
def js(x):return json.dumps(x,sort_keys=True,indent=2)+"\n"
@dataclass(frozen=True)
class State:
    cabin:str
    created:dt.datetime
    insured:bool
    baggage:int
    statuses:tuple[str,...]
    reason:str

def source(path):
    b=(path/"db.json").read_bytes();p=(path/"policy.md").read_bytes()
    assert sha(b)==DB and blob(b)=="c6a1e817aa9102c5822e83affb3595acbc312701" and blob(p)==POLICY
    d=json.loads(b);assert len(d["reservations"])==2000 and len(d["flights"])==300
    result=[]
    for rid,r in sorted(d["reservations"].items()):
        assert rid==r["reservation_id"]
        assert r["cabin"] in ("basic_economy","economy","business") and r["insurance"] in ("yes","no")
        status=tuple(d["flights"][f["flight_number"]]["dates"][f["date"]]["status"] for f in r["flights"])
        assert status and set(status)<=STATUSES
        created=dt.datetime.fromisoformat(r["created_at"]);assert created.tzinfo is None
        reason=REASONS[int(sha("x369:reason:"+rid)[:2],16)%5]
        state=State(r["cabin"].replace("_"," "),created,r["insurance"]=="yes",r["total_baggages"],status,reason)
        result.append((sha(rid),int(sha("x369:segment:"+rid),16)%len(status),state))
    return result

def trajectory(state,j,mix):
    def status(s,value):return replace(s,statuses=s.statuses[:j]+(value,)+s.statuses[j+1:])
    if mix=="A":
        steps=(lambda s:replace(s,baggage=s.baggage+1),lambda s:replace(s,reason="health"),
               lambda s:replace(s,baggage=s.baggage+1),lambda s:status(s,"delayed"),lambda s:replace(s,created=NOW-dt.timedelta(hours=2)),
               lambda s:status(s,"flying"),lambda s:replace(s,cabin="business"),lambda s:status(s,"cancelled"))
    else:
        steps=(lambda s:status(s,"flying"),lambda s:status(s,"landed"),lambda s:status(s,"on time"),
               lambda s:status(s,"cancelled"),lambda s:replace(s,cabin="basic economy"),lambda s:replace(s,created=NOW-dt.timedelta(hours=48)),
               lambda s:replace(s,insured=False),lambda s:replace(s,reason="other"))
    yield state
    for update in steps:
        state=update(state);yield state

def keys(n):return tuple(f"{f}:{j}" for f in ("flown","cancelled") for j in range(n))+("recent","business","insured","covered")
def predicate(s,key):
    if key.startswith("flown:"):return s.statuses[int(key.split(":")[1])] in ("flying","landed")
    if key.startswith("cancelled:"):return s.statuses[int(key.split(":")[1])]=="cancelled"
    if key=="recent":return NOW-dt.timedelta(hours=24)<=s.created<=NOW
    if key=="business":return s.cabin=="business"
    if key=="insured":return s.insured
    if key=="covered":return s.reason in ("health","weather")
    raise ValueError("unknown obligation")

def produce(scope,s):
    n=len(s.statuses);v={k:predicate(s,k) for k in keys(n)}
    flown=[f"flown:{j}" for j in range(n)];cancel=[f"cancelled:{j}" for j in range(n)]
    if any(v[k] for k in flown):
        decision="TRANSFER";chosen=[next(k for k in flown if v[k])]
    else:
        chosen=flown.copy();positive=["recent"]+cancel+["business"]
        if any(v[k] for k in positive):
            decision="ELIGIBLE";chosen.append(next(k for k in positive if v[k]))
        elif v["insured"] and v["covered"]:
            decision="ELIGIBLE";chosen+=["insured","covered"]
        else:
            decision="INELIGIBLE";chosen+=positive+[next(k for k in ("insured","covered") if not v[k])]
    return dict(scope=scope,policy=POLICY,n=n,decision=decision,obligations=[[k,v[k]] for k in chosen]),len(v)

def wellformed(cert,scope,n):
    if cert.get("scope")!=scope or cert.get("policy")!=POLICY or cert.get("n")!=n:return False
    x=cert.get("obligations")
    if not isinstance(x,list) or any(not isinstance(t,list) or len(t)!=2 or not isinstance(t[0],str) or type(t[1]) is not bool for t in x):return False
    d=dict(x)
    if len(d)!=len(x) or not set(d)<=set(keys(n)):return False
    flown={f"flown:{j}":False for j in range(n)};cancel={f"cancelled:{j}":False for j in range(n)}
    decision=cert.get("decision")
    if decision=="TRANSFER":return len(d)==1 and any(d=={k:True} for k in flown)
    if not all(d.get(k) is False for k in flown):return False
    rest={k:v for k,v in d.items() if k not in flown}
    if decision=="ELIGIBLE":
        return rest in [{k:True} for k in ("recent","business",*cancel)] or rest=={"insured":True,"covered":True}
    if decision=="INELIGIBLE":
        base={**cancel,"recent":False,"business":False}
        return rest in [{**base,"insured":False},{**base,"covered":False}]
    return False

def revalidate(cert,scope,s):
    if not wellformed(cert,scope,len(s.statuses)):return False,0
    count=0
    for k,v in cert["obligations"]:
        count+=1
        if predicate(s,k)!=v:return False,count
    return True,count

def snapshot_cmp(a,b):
    checks=0
    for k in ("cabin","created","insured","baggage","statuses","reason"):
        checks+=1
        if getattr(a,k)!=getattr(b,k):return False,checks
    return True,checks

def solve(scope,states,arm):
    last=cert=None
    for i,s in enumerate(states):
        counts=fields=0;rebuild=True
        if i and arm=="blind":rebuild=False
        elif i and arm=="snapshot":
            same,fields=snapshot_cmp(last,s);rebuild=not same
        elif i and arm=="certificate":
            ok,counts=revalidate(cert,scope,s);rebuild=not ok
        if rebuild:
            cert,count=produce(scope,s);counts+=count
        last=s
        yield dict(decision=cert["decision"],checks=counts,fields=fields,rebuild=rebuild,
                   witness=len(cert["obligations"]),certificate_sha256=sha(js(cert)),
                   certificate_bytes=len(js(cert).encode()))

def run(path,out):
    t=time.process_time();base=source(path);prep=time.process_time()-t
    rows={(m,a):[] for m in MIXES for a in ARMS};timing={}
    for a in ARMS:
        t=time.process_time()
        for m in MIXES:
            for scope,j,state in base:
                z=list(solve(scope,trajectory(state,j,m),a))
                rows[m,a].append(dict(scope=scope,steps=z))
        timing[a]=time.process_time()-t
    report=dict(source_rows=len(base),source_cpu=prep,arm_cpu=timing,arms={},gates={})
    for m in MIXES:
        report["arms"][m]={}
        truth=rows[m,"full"]
        for a in ARMS:
            flat=[(g,v) for x,y in zip(truth,rows[m,a]) for g,v in zip(x["steps"],y["steps"])]
            correct=sum(g["decision"]==v["decision"] for g,v in flat)
            metrics=dict(correct=correct,total=len(flat),stale_eligible=sum(g["decision"]!="ELIGIBLE" and v["decision"]=="ELIGIBLE" for g,v in flat),
                stale_transfer=sum(g["decision"]!="TRANSFER" and v["decision"]=="TRANSFER" for g,v in flat),
                missed_eligible=sum(g["decision"]=="ELIGIBLE" and v["decision"]!="ELIGIBLE" for g,v in flat),
                missed_transfer=sum(g["decision"]=="TRANSFER" and v["decision"]!="TRANSFER" for g,v in flat))
            metrics.update({k:sum(v[k] for g,v in flat) for k in ("checks","fields","rebuild","witness","certificate_bytes")})
            report["arms"][m][a]=metrics
    c=[report["arms"][m]["certificate"] for m in MIXES];f=[report["arms"][m]["full"] for m in MIXES]
    report["gates"]=dict(exact=all(x["correct"]==x["total"] for x in c),zero_stale=all(x["stale_eligible"]==0 for x in c),
        pooled=sum(x["checks"] for x in c)<=.7*sum(x["checks"] for x in f),
        both=all(x["checks"]<=.9*y["checks"] for x,y in zip(c,f)),
        blind_error=any(report["arms"][m]["blind"]["stale_eligible"] for m in MIXES))
    out.mkdir(parents=True,exist_ok=True)
    for (m,a),z in rows.items():
        (out/f"{m}-{a}.jsonl").write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in z))
    for a in ARMS:
        correct=sum(report["arms"][m][a]["correct"] for m in MIXES)
        report.setdefault("cpu_per_correct",{})[a]=timing[a]/correct if correct else None
    (out/"report.json").write_text(js(report));return report

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();print(js(run(a.source,a.output)))
