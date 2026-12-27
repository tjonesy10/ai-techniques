"""Counterfactual shared-state eligibility: exact indexes versus proof subscriptions."""
from __future__ import annotations
import argparse, collections, datetime as dt, hashlib, json, time
from pathlib import Path
from tools.x369_eligibility import DB, POLICY, NOW, blob

STATUSES=("flying","landed","cancelled","available","on time","delayed")
REASONS=("plan","airline","health","weather","other")
CABINS=("basic economy","economy","business")
ARMS=("full","index","witness","blind")
def sha(x):return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def pick(m,i,f,values):return values[int(sha("x371:value:"+canon([m,i,f])),16)%len(values)]
def rank(m,keys):return sorted(keys,key=lambda k:(sha("x371:event:"+canon([m,k])),k))
def load(path):
    raw=(path/"db.json").read_bytes();p=(path/"policy.md").read_bytes()
    assert sha(raw)==DB and blob(p)==POLICY
    d=json.loads(raw);reservations={};flights={};reverse=collections.defaultdict(set)
    for rid,r in sorted(d["reservations"].items()):
        assert rid==r["reservation_id"];fk=[]
        for leg in r["flights"]:
            k=(leg["flight_number"],leg["date"]);fk.append(k)
            flights[k]=d["flights"][k[0]]["dates"][k[1]]["status"];reverse[k].add(rid)
        reservations[rid]={"legs":tuple(fk),"cabin":r["cabin"].replace("_"," "),"created_at":r["created_at"],"insurance":r["insurance"]=="yes",
                           "reason":REASONS[int(sha("x371:reason:"+rid),16)%5],"baggage":r["total_baggages"]}
    assert len(reservations)==2000 and len(flights)==3448 and sum(len(r["legs"]) for r in reservations.values())==5003
    # Shared by multiple reservations, consistent with occurrence count on this source.
    occ=collections.Counter(k for r in reservations.values() for k in r["legs"])
    assert sum(v>1 for v in occ.values())==1121
    policy={"recent_hours":24,"covered":("health","weather"),"cabins":("business",)}
    return reservations,flights,policy,reverse

def events(m,rs,flights,reverse):
    occ=collections.Counter(k for r in rs.values() for k in r["legs"])
    fk=iter(rank(m,[k for k,v in occ.items() if v>1]));rk=iter(rank(m,list(rs)))
    policy_events=iter([("recent_hours",6),("covered",("health",)),("cabins",("business","economy")),("recent_hours",24)])
    fields=("reason","insurance","cabin","created_at");n=0;out=[]
    for r in range(16):
        for k in range(4):
            i=r*4+k
            if (m=="A" and (k<2 or (k==2 and r%4))) or (m=="B" and k in (0,3)):
                out.append(("flight",next(fk),"status",pick(m,i,"status",STATUSES)))
            elif (m=="A" and k==2) or (m=="B" and k==2 and r%4==0):
                f,v=next(policy_events);out.append(("policy","global",f,v))
            elif (m=="A" and r%2==0) or (m=="B" and k==1):
                f=fields[n%4];n+=1
                values={"reason":REASONS,"insurance":(False,True),"cabin":CABINS,
                        "created_at":tuple((NOW-dt.timedelta(hours=h)).isoformat(sep=" ") for h in (2,48))}[f]
                out.append(("reservation",next(rk),f,pick(m,i,f,values)))
            else:out.append(("reservation",next(rk),"baggage",None))
    assert len(out)==64
    return out

def update(ev,rs,flights,policy):
    kind,k,f,v=ev
    if kind=="flight":
        old=flights[k];flights[k]=v
    elif kind=="policy":
        old=policy[f];policy[f]=v
    else:
        old=rs[k][f]
        if f=="baggage":v=old+1
        rs[k][f]=v
    if f=="created_at":
        return dt.datetime.fromisoformat(old)!=dt.datetime.fromisoformat(v)
    return old!=v

def evaluate(pred,rid,rs,flights,policy):
    kind,key=pred;r=rs[rid]
    if kind=="flown":return flights[key] in ("flying","landed")
    if kind=="cancelled":return flights[key]=="cancelled"
    if kind=="recent":return NOW-dt.timedelta(hours=policy["recent_hours"])<=dt.datetime.fromisoformat(r["created_at"])<=NOW
    if kind=="business":return r["cabin"] in policy["cabins"]
    if kind=="insured":return r["insurance"]
    if kind=="covered":return r["reason"] in policy["covered"]
    raise ValueError(pred)

def decide(rid,rs,f,p):
    """Short-circuit baseline, returns minimal sufficient conjunction and checks."""
    n=0;neg=[]
    def check(k):
        nonlocal n;n+=1;return evaluate(k,rid,rs,f,p)
    for key in rs[rid]["legs"]:
        k=("flown",key)
        if check(k):return 2,[(k,True)],n
        neg.append((k,False))
    for k in [("recent",None),*(("cancelled",x) for x in rs[rid]["legs"]),("business",None)]:
        if check(k):return 1,neg[:len(rs[rid]["legs"])]+[(k,True)],n
        neg.append((k,False))
    k=("insured",None)
    if not check(k):return 0,neg+[(k,False)],n
    k=("covered",None)
    if check(k):return 1,neg[:len(rs[rid]["legs"])]+[(("insured",None),True),(k,True)],n
    return 0,neg+[(k,False)],n

def dependencies(rid,pred):
    k,key=pred
    if k in ("flown","cancelled"):return (("flight",key,"status"),)
    if k=="recent":return (("reservation",rid,"created_at"),("policy","global","recent_hours"))
    if k=="business":return (("reservation",rid,"cabin"),("policy","global","cabins"))
    if k=="insured":return (("reservation",rid,"insurance"),)
    if k=="covered":return (("reservation",rid,"reason"),("policy","global","covered"))
    raise ValueError(pred)

def subscribed(proof,rid):
    return {(dep,pred) for pred,v in proof for dep in dependencies(rid,pred)}

class Memory:
    def __init__(self):
        self.proofs={};self.index=collections.defaultdict(set);self.references=0;self.mutations=0;self.bytes=0
    def replace(self,rid,proof):
        old=self.proofs.get(rid,[])
        prev=subscribed(old,rid);new=subscribed(proof,rid)
        for dep,pred in prev-new:
            self.index[dep].remove((rid,pred));self.references-=1;self.mutations+=1
            if not self.index[dep]:del self.index[dep]
        for dep,pred in new-prev:
            self.index[dep].add((rid,pred));self.references+=1;self.mutations+=1
        self.bytes+=len(canon(proof).encode())- (len(canon(old).encode()) if rid in self.proofs else 0)
        self.proofs[rid]=proof

def run(path,out,arm):
    results={};source_cpu=0
    for m in ("A","B"):
        t=time.process_time();rs,f,p,rev=load(path);evs=events(m,rs,f,rev);source_cpu+=time.process_time()-t
        ids=sorted(rs);decisions={};memory=Memory() if arm=="witness" else None
        steps=[];start=time.process_time()
        for i,ev in enumerate([None,*evs]):
            t=time.process_time();checks=rebuilt=0;changed=True;candidate=set();checks_by_rid={}
            if ev is None:targets=ids
            else:
                changed=update(ev,rs,f,p);kind,k,field,val=ev
                if arm=="full":targets=ids
                elif arm=="blind" or not changed:targets=[]
                elif arm=="index":
                    targets=sorted(rev[k]) if kind=="flight" else (ids if kind=="policy" else ([k] if field!="baggage" else []))
                else:
                    deps=memory.index.get(ev[:3],set())
                    candidate={r for r,_ in deps}
                    for rid,pred in deps:checks_by_rid.setdefault(rid,set()).add(pred)
                    invalid=[]
                    for rid in sorted(checks_by_rid):
                        proof=dict(memory.proofs[rid]);good=True
                        for pred in sorted(checks_by_rid[rid]):
                            checks+=1
                            if evaluate(pred,rid,rs,f,p)!=proof[pred]:good=False
                        if not good:invalid.append(rid)
                    targets=invalid
            if arm!="witness" or ev is None:candidate=set(targets)
            for rid in targets:
                ans,proof,n=decide(rid,rs,f,p);checks+=n;rebuilt+=1;decisions[rid]=ans
                if memory is not None:memory.replace(rid,proof)
            update_cpu=time.process_time()-t
            steps.append(dict(index=i,event_sha256=sha(canon(ev)),category="initial" if ev is None else ev[0]+":"+ev[2],
                              changed=changed,checks=checks,recomputed=rebuilt,candidates=len(candidate),
                              candidate_digest=sha(canon([sha(r) for r in sorted(candidate)])),update_cpu=update_cpu,
                              references=memory.references if memory else 0,subscription_mutations=memory.mutations if memory else 0,
                              proof_bytes=memory.bytes if memory else 0,decisions="".join(str(decisions[r]) for r in ids)))
        results[m]=dict(scope_digest=sha(canon([sha(r) for r in ids])),events=len(evs),cpu_s=time.process_time()-start,steps=steps)
    out.mkdir(parents=True,exist_ok=True)
    (out/f"{arm}.json").write_text(json.dumps(dict(arm=arm,source_cpu_s=source_cpu,mixes=results),sort_keys=True,indent=2)+"\n")

if __name__=="__main__":
    pa=argparse.ArgumentParser();pa.add_argument("--source",type=Path,required=True);pa.add_argument("--output",type=Path,required=True);pa.add_argument("--arm",choices=ARMS,required=True);a=pa.parse_args()
    run(a.source,a.output,a.arm)
