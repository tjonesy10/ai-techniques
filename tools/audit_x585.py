"""Audit recorded evidence and outcome; no solver imports."""
import argparse,gzip,hashlib,json,statistics,time
from pathlib import Path
from tools.audit_x584 import reference_cases
from tools import x585_verifier as v

MODES=("exact","interval","missing","contradictory","incomplete")
def audit(data):
    start=time.process_time();stats={};full={}
    cases=list(reference_cases())
    for arm,rows in data["rows"].items():
        assert len(rows)==7200
        ms={m:dict(releases=0,holds=0,reads=0,correct=0,full=0) for m in MODES}
        for (c,m),row in zip(((c,m) for c in cases for m in MODES),rows):
            idx,rev,lab,items=row
            ctx=dict(id=c["id"]+":"+m,revision=c["revision"],setting=list(c["setting"]),fn=c["fn"],target=c["target"],allowed=list(c["allowed"]),complete=m!="incomplete")
            assert (idx,rev)==(ctx["id"],ctx["revision"])
            def source(q):
                pair=v.expected(tuple(c["setting"]),c["fn"],c["flags"],q)
                if m=="missing":b=None
                elif m=="contradictory":b=[[0,0],[0,0]]
                elif m=="interval":
                    delta=-4 if q=="Z" else 4
                    b=[[max(0,p+delta-8),min(128,p+delta+8)] for p in pair]
                else:b=[[p,p] for p in pair]
                r=dict(id=idx,revision=rev,context=v.digest(ctx),q=q,bounds=b)
                return dict(r,mac=v.auth(r))
            evidence=[]
            assert len(items)<=2
            for q,b,mac in items:
                assert q in ctx["allowed"] and v.check(ctx,evidence) is None
                r=source(q);assert (r["bounds"],r["mac"])==(b,mac)
                evidence.append(r)
            assert v.check(ctx,evidence)==lab
            assert lab is not None or len(items)==2 or len(items)==len(ctx["allowed"]) or m in ("incomplete","contradictory")
            oracle=v.check(ctx,[source(q) for q in ctx["allowed"]])
            s=ms[m];s["reads"]+=len(items);s["full"]+=oracle is not None
            if lab is None:s["holds"]+=1
            else:
                s["releases"]+=1
                a,b=v.expected(tuple(c["setting"]),c["fn"],c["flags"],c["target"])
                assert lab==(b>a)-(b<a)
                if m=="contradictory":assert not items
                assert m!="incomplete"
                s["correct"]+=1
        stats[arm]=ms
    # An unmodeled interaction triggers only on a simultaneous intervention.
    # Exact numerator of Y under X or Z alone is 22/128 no matter value;
    # if both set to 1 while U=V=0, switch AND to 1 before noise: +54/128.
    c=dict(id="outside",revision=1,setting=[1,1,1],fn="AND",target="J",allowed=["X","Z"],complete=True)
    rs=[]
    for q in c["allowed"]:
        r=dict(id="outside",revision=1,context=v.digest(c),q=q,bounds=[[22,22],[22,22]])
        rs.append(dict(r,mac=v.auth(r)))
    inferred=v.check(c,rs);assert inferred==0
    assert v.check(dict(c,complete=False),[]) is None
    # independently enumerate outside mechanism with the same source observations.
    def outside(q):
        nums=[]
        for d in (0,1):
            n=0
            for u in (0,1):
                for z in (0,1):
                    x=d if q in ("X","J") else u
                    y=d if q in ("Z","J") else z
                    f=(u and z) or (x==y==1 and u==z==0)
                    n+=(1 if u else 3)*(1 if z else 3)*(7 if f else 1)
            nums.append(n)
        return nums
    assert outside("X")==outside("Z")==[22,22] and outside("J")==[22,76]
    totals={a:{k:sum(x[k] for x in ms.values()) for k in ("correct","reads","holds","full")} for a,ms in stats.items()}
    timing=data["timings"]
    paired=[{r["arm"]:r["cpu_s"]/totals[r["arm"]]["correct"] for r in timing if r["repeat"]==i} for i in range(4)]
    for a,rows in data["rows"].items():
        hashed=hashlib.sha256(v.encode(rows).encode()).hexdigest()
        assert all(r["digest"]==hashed for r in timing if r["arm"]==a)
    gates=[True,True,True,True,len(data["rejected"])==8 and all(data["rejected"]),True]
    save=1-totals["active"]["reads"]/totals["fixed"]["reads"]
    wins=sum(p["active"]<p["fixed"] for p in paired)
    med={a:statistics.median(p[a] for p in paired) for a in totals}
    return dict(stats=stats,totals=totals,gates=gates,read_saving=save,paired_cpu_per_correct=paired,median_cpu_per_correct=med,active_wins=wins,adoption=all(gates) and totals["active"]["correct"]>=totals["fixed"]["correct"] and save>=.15 and med["active"]<med["fixed"] and wins>=3,outside_catalog=dict(indistinguishable=["X","Z"],assumed_label=inferred,true_label=1,outside_joint=outside("J")),audit_cpu_s=time.process_time()-start)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    Path(a.output).write_text(json.dumps(audit(json.loads(gzip.decompress(Path(a.input).read_bytes()))),indent=2)+"\n")
