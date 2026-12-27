"""Independent scalar reference checks and strict metric accounting."""
import argparse,json,math,statistics
from pathlib import Path
import numpy as np
def audit(spec,report):
    expected={(s,m,k,n,r) for s in spec["seeds"] for m in spec["rows"] for k,n in spec["projections"] for r in spec["regimes"]}
    seen=set();hits={s:[0,0] for s in spec["seeds"]}; agrees={r:[0,0] for r in spec["regimes"]}
    errors=[];checks=0;ratios=[]
    for row in report["records"]:
        s,m,k,n,r=(row[a] for a in ("seed","m","k","n","regime"))
        key=(s,m,k,n,r)
        assert key in expected and key not in seen
        seen.add(key)
        rng=np.random.default_rng(np.random.SeedSequence([s,m,k,n]))
        x=rng.standard_normal((m,k),dtype=np.float32);w=rng.standard_normal((k,n),dtype=np.float32)
        if r=="scaled":
            scale=np.exp2(np.linspace(-5,5,k,dtype=np.float32));x*=scale;w/=scale[:,None]
        assert row["cache_bytes"]==7*k*n and row["weight_bytes"]==4*k*n
        # Independent quadrant implementation: no imports from candidate runner.
        A,B,C,D=x[:m//2,:k//2],x[:m//2,k//2:],x[m//2:,:k//2],x[m//2:,k//2:]
        E,F,G,H=w[:k//2,:n//2],w[:k//2,n//2:],w[k//2:,:n//2],w[k//2:,n//2:]
        P=(A+D)@(E+H); Q=(C+D)@E; R=A@(F-H); S=D@(G-E)
        T=(A+B)@H; U=(C-A)@(E+F); V=(B-D)@(G+H)
        candidate=np.block([[P+S-T+V,R+T],[Q+S,P-Q+R+U]])
        ref=x.astype(np.float64)@w.astype(np.float64)
        for arm in ("blas","cached","uncached"):
            y=x@w if arm=="blas" else candidate
            relative=float(np.linalg.norm(y-ref)/np.linalg.norm(ref))
            assert math.isclose(row["errors"][arm],relative,rel_tol=1e-5,abs_tol=1e-8)
            assert row["matches"][arm]==int(np.sum(y.argmax(1)==ref.argmax(1)))
            assert len(row["times_ns"][arm])==spec["repeats"]
            assert all(a>0 and b>0 for a,b in row["times_ns"][arm])
            assert 0<=row["matches"][arm]<=m and math.isfinite(row["errors"][arm]) and row["errors"][arm]>=0
            values=row["samples"][arm]
            assert len(values)==13
            for i,(rr,c,v) in enumerate(values):
                assert (rr,c)==(i*m//13,(i*137+17)%n)
                terms=[float(a)*float(b) for a,b in zip(x[rr],w[:,c])]
                target=math.fsum(terms)
                # Conservative forward-error envelope; recorded norm gate is stricter.
                assert abs(v-target)<=0.01*max(1.,math.fsum(abs(a) for a in terms))
                checks+=1
        ratio=(statistics.median(a for a,b in row["times_ns"]["cached"])+row["prep_ns"][0]/spec["amortization"])/statistics.median(a for a,b in row["times_ns"]["blas"])
        ratios.append([s,m,k,n,r,ratio])
        if m>=128:
            hits[s][0]+=int(ratio<=spec["speed_ratio_limit"]);hits[s][1]+=1
        agrees[r][0]+=row["matches"]["cached"];agrees[r][1]+=m
        errors.append(row["errors"]["cached"])
    assert seen==expected
    return {"cases":len(seen),"sample_checks":checks,"large_speed_hits":hits,"top1":agrees,"max_cached_relative_error":max(errors),"ratios":ratios,"gates":{"speed":all(a/b>=spec["required_large_cases_fraction"] for a,b in hits.values()),"relative_error":max(errors)<=spec["relative_error_limit"],"top1":all(a/b>=spec["top1_agreement_limit"] for a,b in agrees.values())}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("spec");p.add_argument("report");p.add_argument("output");a=p.parse_args();spec=json.loads(Path(a.spec).read_text());report=json.loads(Path(a.report).read_text())
    result=audit(spec,report)
    report["records"][0]["samples"]["cached"][0][2]+=1e9
    try:audit(spec,report)
    except AssertionError:result["corrupt_control_rejected"]=True
    else:raise AssertionError("corrupt control accepted")
    Path(a.output).write_text(json.dumps(result,indent=2)+"\n")
