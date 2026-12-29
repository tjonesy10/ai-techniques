"""Independent table/set evaluator and trace audit; no candidate implementation import."""
import json,sys,time,resource
from pathlib import Path
from collections import Counter,defaultdict
from x487_fixtures import ROWS,COLORS,DOMAIN,sources,digest
ALL=set(ROWS)
def as_mask(s):return sum(2**ROWS.index(x) for x in s)
def extension(rule):
    c,a,b,j=rule
    x={(c,n) for n in range(10)}
    y={(q,n) for q in COLORS for n in range(a,b+1)}
    return x.intersection(y) if j=="and" else x.union(y)
FAMILY={as_mask(extension((c,a,b,j))) for c in COLORS for a in range(10) for b in range(a,10) for j in ("and","or")}
def truth(s):
    typ=s["type"];c,a,b,j=s["base"]
    if typ in ("unknown","conflict"):return None
    if typ=="xor":return {(c,i) for i in range(10)} ^ {(q,i) for q in COLORS for i in range(a,b+1)}
    g=extension(s["base"])
    return g^{s["flip"]} if typ=="exception" else g
def validate(r,sh,rev,m):
    expected={"source":sh,"revision":rev,"domain":DOMAIN,"mask":m,"status":"certified"}
    return r==dict(expected,digest=digest(expected))
def audit(d):
    start=time.process_time();d=Path(d)
    data=json.loads((d/"receipts.json").read_text())
    refs={s["id"]:(s,sh,as_mask(extension(h))) for s,sh,h in sources()}
    splits=Counter(s["type"] for s,sh,h in refs.values())
    assert len(refs)==240 and len({sh for s,sh,h in refs.values()})==240
    seen=set();counts=defaultdict(Counter);prior={}; checks=mutants=0
    for r in data:
        ident,arm=r["id"],r["arm"];assert (ident,arm) not in seen;seen.add((ident,arm))
        s,sh,h=refs[ident];g=truth(s);gold=None if g is None else as_mask(g)
        assert r["source"]==sh and r["type"]==s["type"]
        trace=r["trace"];m=r["proposal"];answer=None;cand=set(FAMILY);visited=set();proposal=h;recovered=[]
        assert (gold in FAMILY)==(s["type"]=="ordinary")
        for k,(kind,q,value,visits) in enumerate(trace):
            if kind=="member":
                assert arm in ("passive4","passive8","adaptive4","adaptive8","full") and q not in visited
                order=sorted(set(range(30))-visited,key=lambda i:digest([ident,i]))
                if arm.startswith("adaptive"):
                    expected=min(order,key=lambda i:(abs(sum(1 if (v//2**i)%2 else -1 for v in cand)),i))
                else:expected=order[0]
                assert q==expected and visits==1
                v=None if g is None else int(ROWS[q] in g)
                assert value==v
                if v is not None:cand={x for x in cand if (x//2**q)%2==v}
                visited.add(q)
            elif kind=="clause":
                assert arm in ("clauses","clauses_checked") and q==len(recovered) and q in range(4)
                v=None if g is None else ("xor" if s["type"]=="xor" and q==3 else s["base"][q])
                assert value==v and visits==0
                recovered.append(v)
            elif kind=="equiv":
                assert arm in ("clauses_checked","cegis")
                if arm=="clauses_checked":
                    assert len(recovered)==4 and q==as_mask(extension(tuple(recovered))) and k==4
                else:assert q==proposal
                if g is None:expected="unknown";n=1
                else:
                    guess={x for i,x in enumerate(ROWS) if q//2**i%2}
                    differences=g^guess
                    if differences:
                        ix=min(ROWS.index(x) for x in differences);expected=[ix,int(ROWS[ix] in g)];n=ix+1
                    else:expected="yes";n=30
                assert value==expected and visits==n
                answer=expected
                if isinstance(expected,list):
                    ix,y=expected;cand={x for x in cand if x//2**ix%2==y}
                    if cand:proposal=min(cand)
            else:raise AssertionError(kind)
            checks+=1
        if arm=="blind":expected=h;assert not trace
        elif arm=="clauses":
            assert len(recovered)==4
            expected=as_mask(extension(tuple(recovered))) if recovered[0] is not None and recovered[3] in ("and","or") else None
        elif arm in ("clauses_checked","cegis"):
            expected=trace[-1][1] if answer=="yes" else None
            if arm=="cegis":assert len(trace)<=8
        else:
            budget=30 if arm=="full" else int(arm[-1]);assert len(trace)<=budget
            if arm=="full" and g is not None:assert len(trace)==30
            expected=next(iter(cand)) if len(cand)==1 and trace[-1][2] is not None else None
        assert expected==m
        outcome="hold" if m is None else "correct" if m==gold else "wrong"
        assert outcome==r["outcome"]
        if m is not None and gold is not None:
            pred={x for i,x in enumerate(ROWS) if m//2**i%2};assert r["false_accept"]==len(pred-g) and r["false_reject"]==len(g-pred)
        cs=counts[arm];cs[outcome]+=1;cs["questions"]+=len(trace);cs["rows"]+=sum(t[-1] for t in trace)
        if r["receipt"]:
            rev=s["revision"];rec=r["receipt"];assert outcome=="correct" and validate(rec,sh,rev,m)
            key=(ident.rsplit(":",1)[0],arm)
            tests=[dict(rec,source="stale"),dict(rec,mask=m^1),dict(rec,domain="other"),dict(rec,revision=rev+1),dict(rec,digest="forged"),dict(rec,status="unverified")]
            if key in prior:tests.append(prior[key])
            assert [validate(v,sh,rev,m) for v in tests]==r["controls"]==[False]*len(tests)
            mutants+=len(tests);prior[key]=rec
    assert len(data)==240*9 and len(counts)==9 and all(sum(v.get(k,0) for k in ("hold","correct","wrong"))==240 for v in counts.values())
    score=json.loads((d/"score.json").read_text())
    for arm,v in counts.items():
        for k,n in v.items():assert score["stats"][arm][k]==n
    assert score["digest"]==digest(data)
    repeat=json.loads((Path(sys.argv[2])/"score.json").read_text())
    gates=dict(split=dict(splits)==dict(ordinary=96,exception=48,xor=48,unknown=24,conflict=24),
       active=counts["adaptive8"]["correct"]>counts["passive8"]["correct"],
       clauses_checked=counts["clauses_checked"]["correct"]==96 and counts["clauses_checked"]["wrong"]==0,
       cegis=counts["cegis"]["correct"]>=87 and counts["cegis"]["wrong"]==0 and counts["cegis"]["questions"]/max(1,counts["cegis"]["correct"])<counts["full"]["questions"]/max(1,counts["full"]["correct"]),
       receipt=mutants>0 and all(v["control_accept"]==0 for v in score["stats"].values()),
       audit=repeat["digest"]==score["digest"] and max(repeat["cpu_s"],score["cpu_s"],time.process_time()-start)<=240)
    res=dict(splits=splits,query_checks=checks,receipts=len(data),mutants=mutants,digest=digest(data),gates=gates,cpu_s=time.process_time()-start,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (d/"audit.json").write_text(json.dumps(res,indent=2)+"\n");print(json.dumps(res))
if __name__=="__main__":audit(sys.argv[1])
