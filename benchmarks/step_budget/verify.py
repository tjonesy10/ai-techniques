"""Independent receipt audit: DP reachability + subset table and permit replay."""
import copy,json,sys,time
from pathlib import Path

def audit(c):
    policy=c["policy"]
    rows=c["state"]["jobs"]
    assert len(rows)==24
    jobs={}
    for i,(j,t,w,target,cursor,result) in enumerate(rows):
        assert j==f"j{i:02}" and t=="AB"[i%2]
        weights=json.loads(w)
        assert len(weights)==10 and all(2<=v<=40 and v%2==0 for v in weights)
        # Different algorithm: dynamic subset table via doubling; and bitset DP.
        sums=[0]
        bits=1
        for v in weights:
            sums += [s+v for s in sums]
            bits |= bits<<v
        targetmasks=[m for m,s in enumerate(sums) if s==target]
        assert bool(targetmasks)==bool((bits>>target)&1)
        jobs[j]=(t,sums,target,targetmasks,cursor,result)
    assert sum(bool(v[3]) for v in jobs.values())==(18 if c["seed"]==5901 else 6)
    cursor={j:0 for j in jobs};result={j:None for j in jobs}
    charges={"A":0,"B":0};actual={"A":0,"B":0}
    observed={x["seq"]:x for x in c["crashes"]}
    assert len(observed)==len(c["crashes"])==(2 if c["faulted"] else 0)
    if c["faulted"]:assert [x["fault"] for x in c["crashes"]]==["reserve","compute"]
    checked=set()
    prevjob=""
    idx=0
    def no_eligible(j):
        if result[j] is not None:return
        headroom=min(6000-sum(charges.values()),3600-charges[jobs[j][0]],1024-cursor[j])
        need=1 if policy.startswith("chunk") else 1024-cursor[j]
        assert headroom<need
    for i,(seq,j,start,q,ch,status,used,res) in enumerate(c["state"]["permits"],1):
        assert seq==i and j>=prevjob and result[j] is None and start==cursor[j]
        while rows[idx][0]<j:
            no_eligible(rows[idx][0]);idx+=1
        prevjob=j
        team,sums,target,_,_,_=jobs[j]
        headroom=min(6000-sum(charges.values()),3600-charges[team],1024-start)
        maxq={"whole-retain":1024,"whole-settle":1024,"chunk32":32,"chunk128":128}[policy]
        expected=min(maxq,1024-start,headroom) if policy.startswith("chunk") else min(maxq,1024-start)
        assert q==expected and 0<q<=headroom
        matches=[m for m in range(start,start+q) if sums[m]==target]
        n=matches[0]-start+1 if matches else q
        r=str(matches[0]) if matches else "unsat" if start+q==1024 else None
        if status=="abandoned":
            assert seq in observed and ch==q and used is None and res is None
            o=observed[seq];assert o["actual"]==(0 if o["fault"]=="reserve" else n)
            actual[team]+=o["actual"];checked.add(seq)
        else:
            assert status=="settled" and seq not in observed and used==n and res==r
            assert ch==(q if policy=="whole-retain" else n)
            cursor[j]+=n;result[j]=r;actual[team]+=n
        charges[team]+=ch
        assert sum(charges.values())<=6000 and charges[team]<=3600 and actual[team]<=charges[team]
    for row in rows[idx:]:no_eligible(row[0])
    assert checked==set(observed)
    if c["faulted"]:assert sorted(checked)==[1,2]
    for j,(_,_,_,m,cur,res) in jobs.items():
        assert (cur,res)==(cursor[j],result[j])
        if res=="unsat":assert not m and cur==1024
        elif res is not None:assert m and int(res)==m[0]
    s=c["summary"]
    assert s["completed"]==sum(r is not None for r in result.values())
    assert s["witnesses"]==sum(r not in (None,"unsat") for r in result.values())
    assert s["unsat"]==sum(r=="unsat" for r in result.values())
    assert s["charged"]==sum(charges.values()) and s["actual"]==sum(actual.values())
    assert s["team_charge"]==charges and s["team_actual"]==actual
    assert s["permits"]==len(c["state"]["permits"])

def main(path,dest):
    start=time.perf_counter()
    report=json.loads(Path(path).read_text())
    cases=report["cases"]
    assert len(cases)==16
    assert len({(c["seed"],c["faulted"],c["policy"]) for c in cases})==16
    for c in cases:audit(c)
    for seed in (5901,5902):
        inputsets=[[(r[:4]) for r in c["state"]["jobs"]] for c in cases if c["seed"]==seed]
        assert all(x==inputsets[0] for x in inputsets)
    base=next(c for c in cases if c["policy"]=="chunk32" and c["faulted"])
    mutations=[
      lambda c:c["state"]["permits"][0].__setitem__(4,0),
      lambda c:c["state"]["permits"][0].__setitem__(3,100000),
      lambda c:c["state"]["permits"][1].__setitem__(2,1),
      lambda c:c["crashes"][0].__setitem__("actual",1),
      lambda c:c["state"]["jobs"][0].__setitem__(5,"unsat"),
      lambda c:c["summary"].__setitem__("actual",0),
      lambda c:c["state"]["permits"][0].__setitem__(5,"settled"),
    ]
    rejected=0
    for mutate in mutations:
        c=copy.deepcopy(base);mutate(c)
        try:audit(c)
        except (AssertionError,ValueError,KeyError):rejected+=1
    assert rejected==len(mutations)
    result={"verified_cases":len(cases),"verified_permits":sum(c["summary"]["permits"] for c in cases),
      "crash_observations":sum(len(c["crashes"]) for c in cases),"corruptions_rejected":rejected,"audit_seconds":time.perf_counter()-start}
    Path(dest).write_text(json.dumps(result,indent=2)+"\n");print(result)
if __name__=="__main__":main(*sys.argv[1:])
