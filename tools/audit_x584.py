"""Independent analytical causal oracle, no imports from implementation."""
import argparse, hashlib, hmac, itertools, json, time
from pathlib import Path

def analytic(c,flags,query):
    p,q,n=c["setting"]
    out=[]
    for v in (0,1):
        a=4*v if flags[0] and query!="Z" else p
        b=4*v if flags[1] and query!="X" else q
        k={"AND":a*b,"OR":4*a+4*b-a*b,"XOR":4*a+4*b-2*a*b}[c["fn"]]
        out.append(16*n+(8-2*n)*k)
    return out

def sign(pair):return (pair[1]>pair[0])-(pair[1]<pair[0])

def mac(body):
    return hmac.new(b"X584-public-synthetic-source-only",json.dumps(body,sort_keys=True,separators=(",",":")).encode(),hashlib.sha256).hexdigest()

def reference_cases():
    perms=[["X","Z","J"],["X","Z"],["X"],["Z"],[]]
    flags=list(itertools.product([0,1],repeat=2))
    for i,(s,fn,f,target,perm) in enumerate(itertools.product([(1,1,1),(1,3,1),(3,1,3),(3,3,3)],["AND","OR","XOR"],flags,["X","Z","J"],range(5))):
        for rev in [1,2]:
            yield dict(id=str(i),revision=rev,setting=s,fn=fn,flags=f if rev==1 else tuple(1-z for z in f),target=target,allowed=perms[(perm+rev-1)%5])

def audit(data):
    start=time.process_time()
    cases=list(reference_cases()); metrics={}; valid=True; full_count=0
    for arm in ("active","fixed"):
        rows=data[arm]["rows"]
        assert len(rows)==len(cases)==1440
        releases=reads=full=holds=0; per_target={q:{"releases":0,"reads":0} for q in ("X","Z","J")}
        for c,r in zip(cases,rows):
            assert (r["id"],r["revision"])==(c["id"],c["revision"])
            all_flags=list(itertools.product([0,1],repeat=2))
            labels={f:sign(analytic(c,f,c["target"])) for f in all_flags}
            full_flags=[f for f in all_flags if all(analytic(c,f,q)==analytic(c,c["flags"],q) for q in c["allowed"])]
            full_labels={labels[f] for f in full_flags}
            full+=len(full_labels)==1
            candidates=all_flags[:]; remaining=c["allowed"][:]
            for e in r["evidence"]:
                assert len({labels[f] for f in candidates})>1
                body={k:v for k,v in e.items() if k!="mac"}
                q=e["q"]; assert q in remaining
                if arm=="active":
                    scores=[]
                    for k in remaining:
                        partition={}
                        for f in candidates:partition.setdefault(tuple(analytic(c,f,k)),[]).append(f)
                        scores.append(sum(len(g) for g in partition.values() if len(set(labels[f] for f in g))>1))
                    expected=remaining[scores.index(min(scores))]
                else:expected=remaining[0]
                assert q==expected
                assert body=={"id":c["id"],"revision":c["revision"],"q":q,"pair":analytic(c,c["flags"],q)}
                assert e["mac"]==mac(body)
                remaining.remove(q)
                candidates=[f for f in candidates if analytic(c,f,q)==e["pair"]]
            assert len(r["evidence"])<=2 and r["candidates"]==[list(f) for f in candidates]
            possible={labels[f] for f in candidates}
            if len(possible)>1:
                assert r["label"] is None and (not remaining or len(r["evidence"])==2)
                holds+=1
            else:
                assert r["label"]==next(iter(possible))==labels[c["flags"]]
                releases+=1;per_target[c["target"]]["releases"]+=1
            reads+=len(r["evidence"]);per_target[c["target"]]["reads"]+=len(r["evidence"])
        metrics[arm]=dict(releases=releases,holds=holds,reads=reads,full_oracle=full,per_target=per_target,cpu_s=data[arm]["cpu_s"],wall_s=data[arm]["wall_s"],cpu_per_release=data[arm]["cpu_s"]/releases)
    controls=data["controls"]
    crashes=controls["recoveries"]
    assert len(crashes)==12
    for r in crashes:
        assert r["exit"]==73 and not r["before"] and r["after"]==[r["expected"]] and r["ok"] and r["again"]
        assert r["expected"]["mac"]==mac({k:v for k,v in r["expected"].items() if k!="mac"})
    a,b=metrics["active"],metrics["fixed"]
    gates=[True,True,a["releases"]>=b["releases"] and a["full_oracle"]==b["full_oracle"] and a["releases"]<=a["full_oracle"],len(controls["rejected"])==6 and all(controls["rejected"]) and controls["duplicate"],True,
           all(x["cpu_s"]>0 and x["wall_s"]>0 and x["reads"]==sum(y["reads"] for y in x["per_target"].values()) for x in metrics.values())]
    saving=1-a["reads"]/b["reads"]; adoption=all(gates) and saving>=.15 and a["cpu_per_release"]<b["cpu_per_release"]
    return dict(metrics=metrics,gates=gates,source_reads_reduction=saving,adoption=adoption,audit_cpu_s=time.process_time()-start)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    Path(a.output).write_text(json.dumps(audit(json.loads(Path(a.input).read_text())),indent=2)+"\n")
