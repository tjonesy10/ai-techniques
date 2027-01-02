"""Frozen X669 veto, larger source-disjoint diagnostic, no model holdout claim."""
import argparse
import json
import time
from pathlib import Path
from tools import x669_sciq_veto as v
from tools import x664_sciq as b

SHA="19644360954006d06e9ad3df07bddb34f8535c081b831d48f604603c713ac167"
SIZE=3993099
ROWS=11679
GUARD_SHA="866350910c886f82565c1016e205cc3d099f87bac139b6e4024d1911b683fcc6"

def load(path):
    import pyarrow.parquet as pq
    if path.stat().st_size!=SIZE or b.digest(path)!=SHA:
        raise ValueError("train source identity")
    rows=pq.read_table(path).to_pylist()
    if len(rows)!=ROWS: raise ValueError("train row count")
    return rows

def roster(prior, rows):
    qs={b.norm(x["question"]) for x in prior}
    ss={b.norm(x["support"]) for x in prior}
    counts=dict(invalid=0,prior_overlap=0,duplicate=0)
    pool=[]
    for i,r in enumerate(rows):
        f=b.fields(r)
        if f is None: counts["invalid"]+=1;continue
        q,s,opts=f
        if b.norm(q) in qs or b.norm(s) in ss: counts["prior_overlap"]+=1;continue
        pool.append((b.canonical(q,s,opts),i,q,s,opts))
    records=[]; keys=[]
    for key,i,q,s,opts in sorted(pool):
        qn,sn=b.norm(q),b.norm(s)
        if qn in qs or sn in ss: counts["duplicate"]+=1;continue
        qs.add(qn);ss.add(sn)
        choices=v.choices(q,s,opts)
        records.append([i,*[choices[a] for a in v.ARMS]])
        keys.append(key)
    if len(records)+sum(counts.values())!=len(rows):raise ValueError("roster accounting")
    return dict(arms=list(v.ARMS),records=records,roster_sha256=b.sha("\n".join(keys).encode()),
                source_sha256=SHA,prior_sha256=[b.SHA,v.SHA],exclusions=counts,guard_sha256=GUARD_SHA)

def score(prior,rows,x):
    if x!=roster(prior,rows):raise ValueError("frozen roster or choices differ")
    totals={a:dict(correct=0,wrong=0,hold=0) for a in v.ARMS}
    veto={k:dict(correct=0,wrong=0) for k in ("expanded_only","echo_only","both")}
    audit={a:[0,0,0] for a in v.ARMS}
    for r,*p in x["records"]:
        q,s,opts=b.fields(rows[r]);a=v.audit_choices(q,s,opts)
        if p!=[a[k] for k in v.ARMS]:raise ValueError("alternate match discrepancy")
        target=opts.index(rows[r]["correct_answer"])
        for k,i in zip(v.ARMS,p):
            totals[k]["hold" if i is None else "correct" if i==target else "wrong"]+=1
        for k,i in a.items():
            audit[k][2 if i is None else 0 if i==target else 1]+=1
        if p[1] is not None and p[4] is None:
            k="both" if p[2] is None and p[3] is None else "expanded_only" if p[2] is None else "echo_only"
            veto[k]["correct" if p[1]==target else "wrong"]+=1
    if any(list(totals[a].values())!=audit[a] for a in v.ARMS):raise ValueError("recount discrepancy")
    old,new=totals["literal"],totals["combined"]
    retention=new["correct"]/old["correct"] if old["correct"] else 0
    return dict(counts=totals,veto=veto,retention=retention,diagnostic=len(x["records"]),
                qualification=new["wrong"]==0 and new["correct"]>=20 and retention>=.70 and old["wrong"]>=5)

def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("prepare","score"))
    for n in ("test","validation","train","run"):p.add_argument(n,type=Path)
    a=p.parse_args(); c,t=time.process_time(),time.monotonic()
    if b.digest(Path(v.__file__))!=GUARD_SHA:raise ValueError("X669 guard changed")
    prior=b.read_rows(a.test)+v.read_validation(a.validation); rows=load(a.train)
    f=a.run/"manifest.json"
    if a.stage=="prepare":
        x=roster(prior,rows);f.write_text(json.dumps(x,separators=(",",":"),sort_keys=True)+"\n")
        m={"rows":[dict(row=r,choices=dict(zip(v.ARMS,p)),cohort="diagnostic") for r,*p in x["records"]]}
        result=dict(diagnostic=len(x["records"]),exclusions=x["exclusions"],timings=v.benchmark(rows,m))
    else:result=score(prior,rows,json.loads(f.read_text()))
    result.update(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t,manifest_sha256=b.digest(f))
    b.write(a.run/f"{a.stage}.json",result)
if __name__=="__main__":main()
