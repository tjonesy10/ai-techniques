"""Independent grid and ledger auditor; no model or solver imports."""
import json,hashlib,statistics,sys,copy
from pathlib import Path
from collections import Counter

def adj(a,b):
    return abs(a//10-b//10)+abs(a%10-b%10)==1

def valid(m,p):
    return (isinstance(p,list) and len(p)>0 and p[0]==m["start"] and p[-1]==m["goal"]
            and all(type(x) is int and 0<=x<100 and x not in m["blocked"] for x in p)
            and len(set(p))==len(p) and all(adj(a,b) for a,b in zip(p,p[1:])))

def shortest(m):
    remaining=set(range(100))-set(m["blocked"]);front={m["start"]};remaining-=front
    depth=0
    while front:
        if m["goal"] in front:return depth
        front={y for y in remaining if any(adj(x,y) for x in front)}
        remaining-=front;depth+=1
    raise AssertionError("disconnected")

def audit(r):
    seen=set(r["fit"]["seen"]);assert len(seen)==320
    assert len(r["mixes"])==2
    summary={};runtime_maps=[];runtime_proposals=[]
    for mix,seed in zip(r["mixes"],(5802,5803)):
        assert mix["seed"]==seed and len(mix["maps"])==120
        maps=mix["maps"];gold=[shortest(m) for m in maps]
        for m in maps:
            h=hashlib.sha256(json.dumps(m,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            assert h not in seen;seen.add(h)
        runtime_maps+=maps[:12]
        policies={p["policy"]:p for p in mix["policies"]}
        assert set(policies)=={"greedy","learned-greedy","greedy-cascade","learned-cascade","exact","learned-tie"}
        runtime_proposals += [a["proposal"] for a in policies["learned-greedy"]["rows"][:12]]
        for pol,p in policies.items():
            assert len(p["rows"])==120 and len(p["times"])==3 and all(t>0 for t in p["times"])
            count=Counter()
            for n,(m,goldlen,x) in enumerate(zip(maps,gold,p["rows"])):
                path=x["path"];proposal=x["proposal"]
                found=path is not None
                if found:
                    assert valid(m,path)
                    length=len(path)-1
                    assert length>=goldlen
                    count["valid"]+=1;count["optimal"]+=length==goldlen
                    count["within15"]+=100*length<=115*goldlen
                    count["path_steps"]+=length
                    count["excess"]+=length-goldlen
                count["expanded"]+=x["expanded"];count["greedy_steps"]+=x["steps"]
                count["predicted_rows"]+=x["predicted_rows"];count["fallback"]+=x["fallback"]
                assert x["predicted_rows"]==(100-len(m["blocked"]) if pol.startswith("learned") else 0)
                if pol in ("exact","learned-tie"):
                    assert found and length==goldlen and proposal is None and x["steps"]==0 and not x["fallback"] and x["expanded"]>=1
                else:
                    assert isinstance(proposal,list) and 1<=len(proposal)<=33 and x["steps"]==len(proposal)-1
                    assert proposal[0]==m["start"] and len(set(proposal))==len(proposal)
                    assert all(type(q) is int and 0<=q<100 and q not in m["blocked"] for q in proposal)
                    assert all(adj(a,b) for a,b in zip(proposal,proposal[1:]))
                    good=valid(m,proposal)
                    lb=abs(m["start"]//10-m["goal"]//10)+abs(m["start"]%10-m["goal"]%10)
                    if pol.endswith("cascade"):
                        expected=not good or x["steps"]*100>115*lb
                        assert x["fallback"]==expected and found and 100*length<=115*goldlen
                        assert proposal==policies[pol.removesuffix("-cascade") if pol=="greedy-cascade" else "learned-greedy"]["rows"][n]["proposal"]
                        if expected:assert length==goldlen and x["expanded"]>=1
                        else:assert path==proposal and x["expanded"]==0
                    else:assert found==good and (not good or path==proposal) and not x["fallback"] and x["expanded"]==0
            summary[f"{seed}/{pol}"]={**dict(count),"median_seconds":statistics.median(p["times"]),"mean_excess_valid":count["excess"]/max(1,count["valid"])}
    rt=r["runtime"];snap=rt["snapshot"]
    assert len(rt["rows"])==24 and snap["limits"]==[100,65,65]
    jobs={j[0]:j for j in snap["jobs"]};assert len(jobs)==48
    charge=Counter();states=Counter();attempts=[];workers=[];published=[];decisions=[];releases=[];epochs=[]
    for n,(m,prop,row) in enumerate(zip(runtime_maps,runtime_proposals,rt["rows"])):
        tid=f"t{n:02}";team="A" if n%2==0 else "B"
        assert row["task"]==tid
        for stage,q in (("cheap",2),("exact",5)):
            j=jobs[tid+":"+stage];p=json.loads(j[2]);i=p["inputs"]
            assert j[1]==team and j[3]==q and p["task"]==tid and p["kind"]=="path" and p["epoch"]==1 and p["adapter"]==stage
            assert i["model_sha"]==r["fit"]["model_sha"] and i["start"]==m["start"] and i["end"]==m["goal"] and i["blocked"]==m["blocked"]
            expected={(a,b) for a in range(100) if a not in m["blocked"] for b in range(100) if b not in m["blocked"] and adj(a,b)}
            assert set(map(tuple,i["edges"]))==expected
        stage="cheap";rot=False;idx=0
        while True:
            x=row["stages"][idx];idx+=1;assert x["stage"]==stage
            q=2 if stage=="cheap" else 5;jid=tid+":"+stage
            if charge["root"]+q>100 or charge[team]+q>65:
                assert x["receipt"]=={"state":"held"} and "decision" not in x
                states["held"]+=1;break
            charge["root"]+=q;charge[team]+=q;states[stage]+=1
            a=len(attempts)+1;attempts.append([a,jid,q])
            assert x["receipt"]["state"]=="new"
            raw=x["receipt"]["result"];out=json.loads(raw)
            assert out["payload"]==json.loads(jobs[jid][2])
            ans=out["answer"]
            if stage=="cheap":assert ans==prop
            else:assert valid(m,ans) and len(ans)-1==shortest(m)
            workers.append([a,q,raw]);published.append([jid,a,raw])
            if stage=="cheap" and n%4==0:rot=True
            state="revoked" if rot else ("released" if valid(m,ans) else "invalid")
            assert x["decision"]=={"state":state,"answer":ans};states[state]+=1;decisions.append([jid,state])
            if state=="released":
                releases.append([tid,jid,1,ans]);assert row["replay"]=={"state":"replay","answer":ans};break
            if state!="invalid" or stage=="exact":break
            stage="exact"
        assert len(row["stages"])==idx and row["rotated"]==rot
        epochs.append([tid,2 if rot else 1])
    assert snap["attempts"]==attempts and snap["workers"]==workers and sorted(snap["published"])==sorted(published)
    assert sorted(snap["decisions"])==sorted(decisions) and snap["authority"]==epochs
    assert sorted([[a,b,c,json.loads(d)] for a,b,c,d in snap["releases"]])==sorted(releases)
    return {"summary":summary,"runtime":{"charged":dict(charge),"counts":dict(states)}}

def controls(r):
    bad=[]
    def add(fn):
        c=copy.deepcopy(r);fn(c);bad.append(c)
    add(lambda r:r["mixes"][0]["policies"][4]["rows"][0]["path"].__setitem__(0,-1))
    add(lambda r:r["mixes"][0]["policies"][2]["rows"][0].__setitem__("fallback",not r["mixes"][0]["policies"][2]["rows"][0]["fallback"]))
    add(lambda r:r["mixes"][0]["policies"][1]["rows"][0].__setitem__("predicted_rows",0))
    add(lambda r:r["mixes"][1]["maps"].__setitem__(0,r["mixes"][0]["maps"][0]))
    add(lambda r:r["runtime"]["snapshot"]["attempts"][0].__setitem__(2,0))
    add(lambda r:r["runtime"]["snapshot"]["authority"][0].__setitem__(1,1))
    add(lambda r:r["runtime"]["snapshot"]["releases"][0].__setitem__(2,2))
    for x in bad:
        try:audit(x)
        except (AssertionError,KeyError,ValueError,IndexError,TypeError):continue
        raise AssertionError("mutation accepted")
    return len(bad)

if __name__=="__main__":
    r=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps({**audit(r),"controls":controls(r)},sort_keys=True,indent=2))
