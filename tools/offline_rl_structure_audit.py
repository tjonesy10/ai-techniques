"""X76 independent rational oracle, logged sample and rollout replay."""
import json,hashlib,random,sys,copy,statistics
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from collections import defaultdict
METHODS=("safe","shortcut","oracle","pooled","phase","indexed","indexed3","batch_q","q1","q8")
MIX=("S","V");LOGS=("random","biased");BUDGETS=(128,512,2048);SEEDS=range(210,218)

def p(m,h,a):return F((80,65)[a] if m=="S" else (85,30)[a] if h>3 else (30,95)[a],100)
def move(m,h,s,a,u):
    if u<float(p(m,h,a)):return min(5,s+a+1)
    return 6 if a else s
def generate(m,b,n,seed):
    generator=random.Random(seed);records=[];left=7;pos=0
    for i in range(n):
        choice=int(generator.random()<(0.05 if b=="biased" else 0.5))
        dest=move(m,left,pos,choice,generator.random())
        records.append([left,pos,choice,dest])
        left-=1
        pos=dest
        if left==0 or pos in (5,6):left=7;pos=0
    return records
def value(m,pi=None):
    @lru_cache(None)
    def rec(h,s):
        if s==5:return F(1)
        if s==6 or h==0:return F(0)
        def val(a):
            pr=p(m,h,a)
            return pr*rec(h-1,min(5,s+1+a))+(1-pr)*rec(h-1,6 if a else s)
        return max(val(0),val(1)) if pi is None else val(pi[h-1][s])
    return rec(7,0)
def rollout(m,pi,seed,support):
    rng=random.Random(seed+20000);w=steps=unseen=0
    for _ in range(128):
        draws=[rng.random() for i in range(7)];pos=0;unsupported=False
        for i,u in enumerate(draws):
            if pos in (5,6):break
            h=7-i;a=pi[h-1][pos];steps+=1
            if (h,pos,a) not in support:unsupported=True
            pos=move(m,h,pos,a,u)
        w+=pos==5;unseen+=unsupported
    return w,steps,unseen
def ids(row):return tuple(row[k] for k in ("mix","logging","budget","seed"))
@lru_cache(None)
def log_info(m,b,n,se):
    ls=generate(m,b,n,se)
    return ls,hashlib.sha256(json.dumps(ls,separators=(",",":")).encode()).hexdigest(),{tuple(r[:3]) for r in ls},sum(r[2] for r in ls)
def model_reference(k,ls):
    # Exact per-observation backups independently reconstruct learned model.
    v=[F(0)]*5+[F(1),F(0)];policy=[]
    for h in range(1,8):
        vv=[];row=[]
        for s in range(5):
            qs=[]
            for a in range(2):
                observed=[t for hh,ss,aa,t in ls if ss==s and aa==a and
                          (k=="pooled" or (k=="phase" and (hh>=4)==(h>=4)) or (k not in ("pooled","phase") and hh==h))]
                qs.append(sum((v[t] for t in observed),F(0))/len(observed) if len(observed)>=(3 if k=="indexed3" else 1) else F(0))
            a=int(qs[1]>qs[0]);row.append(a);vv.append(qs[a])
        v=vv+[F(1),F(0)];policy.append(row)
    return policy
def check(row):
    m,b,n,se=ids(row);k=row["method"];pi=row["pi"]
    ls,dg,support,shortcuts=log_info(m,b,n,se)
    assert row["log_sha"]==dg and row["log_support"]==len(support) and row["log_shortcuts"]==shortcuts
    assert len(pi)==7 and all(len(line)==5 and all(type(a)==int and a in (0,1) for a in line) for line in pi)
    v=value(m,pi);oracle=value(m)
    assert abs(float(v)-row["exact"])<1e-11 and v<=oracle
    if k=="oracle":assert v==oracle
    if k in ("safe","shortcut"):assert all(a==int(k=="shortcut") for line in pi for a in line)
    if k in ("pooled","phase","indexed","indexed3","batch_q"):assert pi==model_reference(k,ls)
    assert rollout(m,pi,se,support)==(row["wins"],row["steps"],row["unsupported_episodes"])
    expected=0 if k in METHODS[:3] else 8*n if k=="q8" else 2*n if k=="batch_q" else n
    assert row["sample_reads"]==expected
    assert row["backups"]==(0 if k in ("safe","shortcut","q1","q8") else 70)
def structure(rows):
    expected={(m,b,n,se,k) for m in MIX for b in LOGS for n in BUDGETS for se in SEEDS for k in METHODS}
    assert len(rows)==len(expected) and {ids(r)+(r["method"],) for r in rows}==expected
def parity(rows):
    paired=defaultdict(dict)
    for r in rows:
        if r["method"] in ("indexed","batch_q"):paired[ids(r)][r["method"]]=r["pi"]
    assert len(paired)==96
    assert all(v["indexed"]==v["batch_q"] for v in paired.values())
def main(rows):
    structure(rows);parity(rows)
    for r in rows:check(r)
    groups=defaultdict(list)
    for r in rows:groups[(r["mix"],r["logging"],r["budget"],r["method"])].append(r)
    out={}
    for (m,b,n,k),rs in groups.items():
        x=out.setdefault(m,{}).setdefault(b,{}).setdefault(str(n),{})
        vals=[r["exact"] for r in rs]
        x[k]={"mean":round(statistics.mean(vals),6),"min":round(min(vals),6),"max":round(max(vals),6),"wins":sum(r["wins"] for r in rs),"unsupported_episodes":sum(r["unsupported_episodes"] for r in rs),"sample_reads":sum(r["sample_reads"] for r in rs)}
    r=next(r for r in rows if r["method"]=="indexed");controls=[]
    for field in ("log_sha","pi","exact","wins","sample_reads"):
        bad=copy.deepcopy(r)
        if field=="pi":bad[field][0][0]=7
        elif field=="log_sha":bad[field]="0"*64
        else:bad[field]+=1
        try:check(bad)
        except AssertionError:controls.append(field)
        else:raise AssertionError(field)
    try:structure(rows[:-1])
    except AssertionError:controls.append("missing_row")
    else:raise AssertionError("missing row")
    broken=copy.deepcopy(rows);x=next(r for r in broken if r["method"]=="indexed");x["pi"][0][0]^=1
    try:parity(broken)
    except AssertionError:controls.append("parity")
    else:raise AssertionError("parity")
    return dict(rows=len(rows),unique_logs=96,rollouts=len(rows)*128,parity_pairs=96,controls=controls,aggregates=out)
if __name__=="__main__":
    report=main(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(report["rows"],report["rollouts"],report["controls"])
