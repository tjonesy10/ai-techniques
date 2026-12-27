"""Independent source/event replay and witness dependency audit for X371."""
from __future__ import annotations
import argparse, collections, datetime as dt, hashlib, json, time
from pathlib import Path
from tools.x369_eligibility import DB,POLICY,NOW

def compact(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def h(v):return hashlib.sha256(v if isinstance(v,bytes) else v.encode()).hexdigest()
def pick(m,i,f,vals):return vals[int(h("x371:value:"+compact([m,i,f])),16)%len(vals)]
def rank(m,keys):return sorted(keys,key=lambda k:(h("x371:event:"+compact([m,k])),k))
def load(path,m):
    raw=(path/"db.json").read_bytes();policy_file=(path/"policy.md").read_bytes()
    assert h(raw)==DB and hashlib.sha1(b"blob "+str(len(policy_file)).encode()+b"\x00"+policy_file).hexdigest()==POLICY
    d=json.loads(raw);reservations={};links={};status={};reasons=["plan","airline","health","weather","other"]
    for rid,record in d["reservations"].items():
        keys=[(leg["flight_number"],leg["date"]) for leg in record["flights"]];links[rid]=keys
        reservations[rid]=[dt.datetime.fromisoformat(record["created_at"]),record["cabin"].replace("_"," "),record["insurance"]=="yes",
                           reasons[int(h("x371:reason:"+rid),16)%5],record["total_baggages"]]
        for key in keys:status[key]=d["flights"][key[0]]["dates"][key[1]]["status"]
    counts=collections.Counter(k for keylist in links.values() for k in keylist)
    fr=rank(m,[k for k,c in counts.items() if c>1]);rr=rank(m,list(links))
    policies=[("recent_hours",6),("covered",("health",)),("cabins",("business","economy")),("recent_hours",24)]
    rfields=["reason","insurance","cabin","created_at"];values=[reasons,[False,True],["basic economy","economy","business"],
              [(NOW-dt.timedelta(hours=x)).isoformat(sep=" ") for x in [2,48]]]
    nf=nr=np=nrfield=0;events=[]
    for i in range(64):
        round,slot=divmod(i,4)
        if m=="A":
            typ="flight" if slot in (0,1) else ("policy" if round%4==0 else "flight") if slot==2 else ("relevant" if round%2==0 else "baggage")
        else:
            typ="flight" if slot in (0,3) else "relevant" if slot==1 else "policy" if round%4==0 else "baggage"
        if typ=="flight":
            key=fr[nf];nf+=1
            val=pick(m,i,"status",["flying","landed","cancelled","available","on time","delayed"]);events.append(("flight",key,"status",val))
        elif typ=="policy":
            k,v=policies[np];np+=1;events.append(("policy","global",k,v))
        elif typ=="relevant":
            f=nrfield%4;nrfield+=1;events.append(("reservation",rr[nr],rfields[f],pick(m,i,rfields[f],values[f])));nr+=1
        else:events.append(("reservation",rr[nr],"baggage",None));nr+=1
    return reservations,links,status,[24,{"health","weather"},{"business"}],events

def apply(ev,r,f,p):
    category,key,field,val=ev
    if category=="flight":old=f[key];f[key]=val
    elif category=="policy":
        i=["recent_hours","covered","cabins"].index(field);old=p[i];val=set(val) if i else val;p[i]=val
    else:
        i=["created_at","cabin","insurance","reason","baggage"].index(field);old=r[key][i]
        val=old+1 if i==4 else dt.datetime.fromisoformat(val) if i==0 else val;r[key][i]=val
    return old!=val

def predicates(rid,r,links,f,p):
    created,cabin,insured,reason,_=r[rid];keys=links[rid]
    q={("F",k):f[k] in ("flying","landed") for k in keys}
    q.update({("C",k):f[k]=="cancelled" for k in keys})
    q.update({("R",None):0<=(NOW-created).total_seconds()<=3600*p[0],("B",None):cabin in p[2],
              ("I",None):insured,("H",None):reason in p[1]})
    return q

def independent(rid,r,links,f,p):
    q=predicates(rid,r,links,f,p)
    fs=[("F",k) for k in links[rid]];pos=[("R",None)]+[("C",k) for k in links[rid]]+[("B",None)]
    i=("I",None);hh=("H",None)
    yes=[k for k in fs if q[k]]
    if yes:return 2,{yes[0]:True},fs.index(yes[0])+1
    yes=[k for k in pos if q[k]]
    base={k:False for k in fs}
    if yes:return 1,{**base,yes[0]:True},len(fs)+pos.index(yes[0])+1
    if q[i] and q[hh]:return 1,{**base,i:True,hh:True},len(fs)+len(pos)+2
    return 0,{**base,**{k:False for k in pos},(hh if q[i] else i):False},len(fs)+len(pos)+1+int(q[i])

def deps(rid,k):
    kind,key=k
    if kind in {"F","C"}:return {("flight",key,"status")}
    local={"R":"created_at","B":"cabin","I":"insurance","H":"reason"}
    glob={"R":"recent_hours","B":"cabins","H":"covered"}
    out={("reservation",rid,local[kind])}
    if kind in glob:out.add(("policy","global",glob[kind]))
    return out

def digest(ids):return h(compact([h(x) for x in sorted(ids)]))
def verify_candidate(row,ids):assert row["candidates"]==len(ids) and row["candidate_digest"]==digest(ids)
def audit(source,out):
    runs={a:json.loads((out/(a+".json")).read_text()) for a in ("full","index","witness","blind")}
    rep={"mixes":{},"audited":0,"corruption_rejected":0};total={a:collections.Counter() for a in runs}
    for m in ("A","B"):
        r,links,f,p,evs=load(source,m);ids=sorted(r);proofs={};stats={a:collections.Counter() for a in runs};initial=None
        reverse={key:{rid for rid,ks in links.items() if key in ks} for key in {ev[1] for ev in evs if ev[0]=="flight"}}
        for i,ev in enumerate([None,*evs]):
            change=True if ev is None else apply(ev,r,f,p)
            ref={rid:independent(rid,r,links,f,p) for rid in ids}
            expected="".join(str(ref[rid][0]) for rid in ids)
            if i==0:initial=expected
            if ev is None:candidates=set(ids);invalid=set(ids);repair_cost=0
            elif not change:candidates=set();invalid=set();repair_cost=0
            else:
                selected={rid:{k for k in proof if ev[:3] in deps(rid,k)} for rid,proof in proofs.items()}
                selected={rid:ks for rid,ks in selected.items() if ks}
                candidates=set(selected);invalid=set();repair_cost=sum(map(len,selected.values()))
                for rid,ks in selected.items():
                    current=predicates(rid,r,links,f,p)
                    if any(current[k]!=proofs[rid][k] for k in ks):invalid.add(rid)
            for rid in invalid:proofs[rid]=ref[rid][1]
            references=sum(len(deps(rid,k)) for rid,proof in proofs.items() for k in proof)
            idx=set(ids) if not i else set() if not change else (reverse[ev[1]] if ev[0]=="flight" else set(ids) if ev[0]=="policy" else {ev[1]} if ev[2]!="baggage" else set())
            for a,run in runs.items():
                mix=run["mixes"][m];step=mix["steps"][i];ans=step["decisions"]
                assert mix["scope_digest"]==digest(ids) and step["index"]==i and step["event_sha256"]==h(compact(ev)) and step["changed"]==change
                assert len(ans)==len(expected)
                expected_candidates=set(ids) if a=="full" else idx if a=="index" else candidates if a=="witness" else set(ids) if not i else set()
                verify_candidate(step,expected_candidates)
                targets=invalid if a=="witness" else expected_candidates
                expected_checks=sum(ref[rid][2] for rid in targets)+(repair_cost if a=="witness" else 0)
                assert step["checks"]==expected_checks and step["recomputed"]==len(targets)
                if a=="witness":assert step["references"]==references
                assert ans==(initial if a=="blind" else expected)
                z=stats[a];z["correct"]+=sum(x==y for x,y in zip(ans,expected));z["n"]+=len(ans)
                z["stale_eligible"]+=sum(x=="1" and y!="1" for x,y in zip(ans,expected))
                z["stale_transfer"]+=sum(x=="2" and y!="2" for x,y in zip(ans,expected))
                for k in ("checks","recomputed","candidates"):z[k]+=step[k]
                rep["audited"]+=len(ans)
                if i==0 and a=="witness":
                    bad=dict(step);bad["candidate_digest"]=digest(set(ids)-{ids[0]})
                    try:verify_candidate(bad,set(ids))
                    except AssertionError:rep["corruption_rejected"]+=1
                    else:raise AssertionError("omission accepted")
                    altered=("1" if expected[0]!="1" else "0")+expected[1:]
                    try:assert altered==expected
                    except AssertionError:rep["corruption_rejected"]+=1
            # Updating decisions through the proof trace cannot be trusted if it disagrees with reference.
            for rid,proof in proofs.items():
                cur=predicates(rid,r,links,f,p);assert all(cur[k]==v for k,v in proof.items())
        rep["mixes"][m]={a:dict(z) for a,z in stats.items()}
        for a,z in stats.items():total[a].update(z)
    rep["pooled"]={a:dict(z) for a,z in total.items()}
    rep["gates"]={"exact":all(total[a]["correct"]==260000 and not total[a]["stale_eligible"] and not total[a]["stale_transfer"] for a in ("index","witness")),
                   "checks":total["witness"]["checks"]<=.7*total["index"]["checks"],
                   "each_mix":all(z["witness"]["checks"]<=z["index"]["checks"] for z in rep["mixes"].values()),
                   "blind":total["blind"]["stale_eligible"]>0,"audit":rep["audited"]==1040000 and rep["corruption_rejected"]==4}
    (out/"audit.json").write_text(json.dumps(rep,sort_keys=True,indent=2)+"\n")
    return rep
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--source",type=Path,required=True);a.add_argument("--output",type=Path,required=True);p=a.parse_args();print(json.dumps(audit(p.source,p.output),sort_keys=True))
