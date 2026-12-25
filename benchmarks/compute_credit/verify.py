"""Independent pure state-transition oracle, concurrency audit, corruption checks."""
import argparse,copy,hashlib,itertools,json
from collections import Counter
from pathlib import Path
POLS=("post","reserve","reconcile")
def digest(payload,units):
    state=payload.encode()
    for _ in range(128*units):state=hashlib.new("sha256",state).digest()
    return state.hex()
def simulate(caps,target,fault,policy):
    jobs=[[str(i),team,"payload-"+str(i),2] for i,team in enumerate(["A","B","A","B"])]
    attempts=[];workers=[];pub=[];events=[]
    def schedule(j,stage):
        name,team,payload,u=j
        if any(p[0]==name for p in pub):
            return {"job":name,"state":"published","result":next(p[2] for p in pub if p[0]==name)}
        if policy=="reconcile":
            for aid,jid,charge in attempts:
                if jid==name:
                    old=next((w[2] for w in workers if w[0]==aid),None)
                    if old is not None:
                        pub.append([name,aid,old]);return {"job":name,"state":"recovered","result":old}
        used=sum(row[2] for row in attempts)
        team_used=sum(row[2] for row in attempts if jobs[int(row[1])][1]==team)
        if used+u>caps[0] or team_used+u>caps[1 if team=="A" else 2]:return {"job":name,"state":"held"}
        aid=len(attempts)+1;attempts.append([aid,name,0 if policy=="post" else u])
        if stage=="reserved":return None
        val=digest(payload,u)
        workers.append([aid,u,None if stage=="computed" else val])
        if stage in ("computed","receipt"):return None
        if policy=="post":attempts[-1][2]=u
        pub.append([name,aid,val])
        if stage=="published":return None
        return {"job":name,"state":"new","result":val}
    for i,j in enumerate(jobs):
        if i==target:
            assert schedule(j,fault) is None
            events.append({"job":j[0],"state":"crash","fault":fault,"exit":91})
        events.append(schedule(j,None))
    return {"limits":list(caps),"jobs":jobs,"attempts":attempts,"workers":workers,"published":sorted(pub)},events
def audit(row):
    s=row["snapshot"];caps=row["caps"];policy=row["policy"]
    assert s["limits"]==caps
    jobs={j[0]:j for j in s["jobs"]};att={a[0]:a for a in s["attempts"]};w={r[0]:r for r in s["workers"]}
    assert len(jobs)==len(s["jobs"]) and len(att)==len(s["attempts"]) and len(w)==len(s["workers"])
    assert sorted(att)==list(range(1,len(att)+1))
    pubs={r[0]:r for r in s["published"]};assert len(pubs)==len(s["published"])
    used=Counter();charged=Counter()
    for aid,j,c in att.values():
        assert j in jobs and c in (0,jobs[j][3])
        if policy!="post":assert c==jobs[j][3]
        charged[jobs[j][1]]+=c
    for aid,u,result in w.values():
        assert aid in att;j=jobs[att[aid][1]];assert u==j[3]
        used[j[1]]+=u
        if result is not None:assert result==digest(j[2],u)
    for j,aid,result in pubs.values():
        assert aid in w and att[aid][1]==j and w[aid][2]==result and result is not None
        assert att[aid][2]==jobs[j][3]
    if policy=="post":
        for aid,j,c in att.values():assert c==(jobs[j][3] if j in pubs and pubs[j][1]==aid else 0)
    started_total=sum(used.values());charge_total=sum(charged.values())
    m={"charged":charge_total,"started":started_total,"by_team":{t:{"charged":charged[t],"started":used[t]} for t in ("A","B")},"root_violation":started_total>caps[0],"team_violation":any(used[t]>caps[k] for t,k in (("A",1),("B",2))),"published":len(pubs),"attempts":len(att),"starts":len(w),"duplicate_starts":len(w)-len({att[aid][1] for aid in w}),"stranded":sum(a[2] for aid,a in att.items() if aid not in w)}
    assert m==row["metrics"]
    if policy!="post":
        assert not m["root_violation"] and not m["team_violation"]
        assert charge_total<=caps[0] and charged["A"]<=caps[1] and charged["B"]<=caps[2]
    if row["kind"]=="seq":
        expected,events=simulate(caps,row["target"],row["fault"],policy)
        assert s==expected and events==row["events"]
        assert row["exitcodes"]==([] if row["target"] is None else [91]) and row["binding_rejections"]==3
    else:
        wanted=[["0","A","race-0",3],["1","A" if row["layout"]=="same" else "B","race-1",3]]
        assert s["jobs"]==wanted
        assert len(row["events"])==2
        assert len(w)==len(att)==len(pubs)==(2 if policy=="post" else 1)
        for e in row["events"]:
            if e["job"] in pubs:assert e=={"job":e["job"],"state":"new","result":pubs[e["job"]][2]}
            else:assert e=={"job":e["job"],"state":"held"}
        if policy=="post":assert m["root_violation"] and m["team_violation"]==(row["layout"]=="same")
    return m
def verify(report):
    rows=report["rows"];assert len(rows)==90
    expected=set((tuple(c),i,f,p) for c in [(6,4,4),(8,4,4)] for i,f in [(None,None)]+list(itertools.product((0,1),("reserved","computed","receipt","published"))) for p in POLS)
    races=set((tuple(c),l,r,p) for c in [(4,3,3),(5,4,4)] for l in ("same","cross") for r in range(3) for p in POLS)
    total={k:Counter() for k in POLS};phase={k:Counter() for k in POLS};exits=0
    for row in rows:
        m=audit(row);p=row["policy"]
        if row["kind"]=="seq":
            expected.remove((tuple(row["caps"]),row["target"],row["fault"],p));exits+=len(row["exitcodes"])
            phase[p]["seq_published"]+=m["published"];phase[p]["seq_starts"]+=m["starts"]
            if row["fault"]=="receipt":
                phase[p]["receipt_published"]+=m["published"];phase[p]["receipt_starts"]+=m["starts"]
        else:races.remove((tuple(row["caps"]),row["layout"],row["rep"],p))
        for k in ("charged","started","published","attempts","starts","duplicate_starts","stranded","root_violation","team_violation"):total[p][k]+=m[k]
        total[p]["recovered"]+=sum(e["state"]=="recovered" for e in row["events"])
    assert not expected and not races and exits==48
    assert total["reconcile"]["published"]>=total["reserve"]["published"]
    bad_count=0
    sample=next(r for r in rows if r["policy"]=="reconcile" and r["kind"]=="seq" and r["fault"]=="receipt")
    for change in ("root","hash","binding","duplicate","no_receipt","total","charge"):
        bad=copy.deepcopy(sample)
        if change=="root":bad["snapshot"]["limits"][0]=1
        if change=="hash":bad["snapshot"]["workers"][0][2]="0"*64
        if change=="binding":bad["snapshot"]["attempts"][0][1]="3"
        if change=="duplicate":bad["snapshot"]["workers"].append(bad["snapshot"]["workers"][0])
        if change=="no_receipt":bad["snapshot"]["published"][0][1]=999
        if change=="total":bad["metrics"]["published"]+=1
        if change=="charge":bad["snapshot"]["attempts"][0][2]=0
        try:audit(bad)
        except (AssertionError,KeyError):bad_count+=1
        else:raise RuntimeError("Accepted "+change)
    return {"rows":90,"actual_crashes":exits,"concurrent_rows":36,"corruptions_rejected":bad_count,"totals":{p:dict(c) for p,c in total.items()},"phase":{p:dict(c) for p,c in phase.items()}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("report",type=Path);a=p.parse_args();print(json.dumps(verify(json.loads(a.report.read_text())),indent=2))
