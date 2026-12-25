"""Independent audit; imports no runtime nor generator."""
import copy,json,sys
from collections import Counter
from pathlib import Path

def check(t,a):
    i=t["inputs"]
    if not isinstance(a,list) or not a:return False
    if t["kind"]=="path":
        edges={tuple(e) for e in i["edges"]}
        return all(type(x) is int for x in a) and a[0]==i["start"] and a[-1]==i["end"] and len(set(a))==len(a) and set(zip(a,a[1:]))<=edges
    if t["kind"]=="subset":
        if not all(type(x) is int and 0<=x<len(i["values"]) for x in a):return False
        mask=sum(1<<x for x in set(a))
        return mask.bit_count()==len(a) and sum(v for n,v in enumerate(i["values"]) if mask>>n&1)==i["target"]
    deleted=[e["target"] for e in i["events"] if e["type"]=="retract"]
    live=[e for e in i["events"] if e["type"]=="set" and e["key"]==i["key"] and e["id"] not in deleted]
    return bool(live) and a==[live[-1]["id"],live[-1]["value"]]

def audit(report):
    totals={}
    assert len(report["results"])==6
    sources={}
    for r in report["results"]:
        policy=r["policy"];seed=r["seed"];s=r["snapshot"]
        key=f"{seed}/{policy}"
        assert key not in totals and policy in ("receipt-only","exact","cascade") and seed in (57,58)
        cases=r["cases"]
        assert len(cases)==36
        tasks=[c["task"] for c in cases]
        assert Counter(t["kind"] for t in tasks)=={"path":12,"subset":12,"memory":12}
        if seed in sources:assert sources[seed]==tasks
        else:sources[seed]=tasks
        counts=Counter();charges=Counter();exp_attempts=[];exp_publish=[];exp_workers=[];exp_decisions=[];exp_releases=[];epochs=[]
        jobs={j[0]:j for j in s["jobs"]}
        assert len(jobs)==72 and s["limits"]==[120,70,70]
        for n,c in enumerate(cases):
            t=c["task"];tid=t["id"];team=t["team"]
            assert tid==f"t{n:02}" and team==("A" if n%2==0 else "B") and t["epoch"]==1
            stage="exact" if policy=="exact" else "cheap"; idx=0;rot=False
            for st,q in (("cheap",2),("exact",5)):
                p={"task":tid,"kind":t["kind"],"inputs":t["inputs"],"epoch":1,"adapter":st,"version":"typed-v1"}
                j=jobs[tid+":"+st]
                assert j[1]==team and json.loads(j[2])==p and j[3]==q
            while True:
                step=c["stages"][idx];idx+=1
                assert step["stage"]==stage
                q=2 if stage=="cheap" else 5;job=tid+":"+stage
                if charges["root"]+q>120 or charges[team]+q>70:
                    assert step["artifact"]=={"state":"held"} and "decision" not in step
                    counts["held"]+=1;break
                charges["root"]+=q;charges[team]+=q;counts[stage]+=1
                aid=len(exp_attempts)+1
                exp_attempts.append([aid,job,q])
                art=step["artifact"]
                assert art["state"]=="new"
                out=json.loads(art["result"]);ans=out["answer"]
                assert out["payload"]==json.loads(jobs[job][2])
                exp_workers.append([aid,q,art["result"]]);exp_publish.append([job,aid,art["result"]])
                if n%6==0:rot=True
                good=check(t,ans)
                # Exact workers are independently checked even when revoked.
                if stage=="exact":assert good
                state="released" if policy=="receipt-only" else ("revoked" if rot else ("released" if good else "invalid"))
                assert step["decision"]=={"state":state,"answer":ans}
                exp_decisions.append([job,state])
                if state=="released":
                    counts["valid_release" if good and not rot else "invalid_release"]+=1
                    counts["wrong_answer"]+=not good;counts["revoked_release"]+=rot
                    exp_releases.append([tid,job,1,ans])
                    assert c["replay"]=={"state":"historical" if rot else "replay","answer":ans}
                else:
                    counts[state]+=1
                if policy=="cascade" and stage=="cheap" and state=="invalid":
                    stage="exact";continue
                break
            assert ("replay" in c)==(c["stages"][-1].get("decision",{}).get("state")=="released")
            assert idx==len(c["stages"]) and c["rotated"]==rot
            epochs.append([tid,2 if rot else 1])
        assert s["attempts"]==exp_attempts and s["workers"]==exp_workers
        assert sorted(s["published"])==sorted(exp_publish) and sorted(s["decisions"])==sorted(exp_decisions)
        assert s["authority"]==epochs
        assert sorted([[a,b,c,json.loads(d)] for a,b,c,d in s["releases"]])==sorted(exp_releases)
        totals[key]={**dict(counts),"charged":dict(charges)}
    return totals

def negative_controls(report):
    mutations=[]
    def add(fn):
        bad=copy.deepcopy(report);fn(bad["results"][0]);mutations.append(bad)
    add(lambda r:r["snapshot"]["attempts"][0].__setitem__(2,0))
    add(lambda r:r["snapshot"]["releases"][0].__setitem__(2,2))
    add(lambda r:r["snapshot"]["authority"][0].__setitem__(1,1))
    add(lambda r:r["snapshot"]["workers"][0].__setitem__(2,"{}"))
    add(lambda r:r["cases"][0]["stages"][0]["decision"].__setitem__("state","revoked"))
    add(lambda r:r["snapshot"]["jobs"][0].__setitem__(3,1))
    add(lambda r:r["cases"][0].__setitem__("rotated",False))
    for bad in mutations:
        try:audit(bad)
        except (AssertionError,KeyError,ValueError,IndexError):continue
        raise AssertionError("corruption escaped")
    return len(mutations)

if __name__=="__main__":
    r=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps({"totals":audit(r),"controls":negative_controls(r)},sort_keys=True,indent=2))
