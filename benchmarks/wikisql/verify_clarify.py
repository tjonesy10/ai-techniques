"""Independent allocation replay, exact source slot and SQLite receipt checks."""
import bisect,copy,hashlib,json,pickle,random,sqlite3,sys,time
from pathlib import Path
from . import model as m
from .verify import sqlanswer
from .clarify import read_new,EXPECTED

def independent_plans(rows,cal):
    ids=[r["idx"] for r in rows];rng=random.Random(6201);rng.shuffle(ids)
    random_order=[[i,rng.randrange(3)] for i in ids]
    ranks={"random":random_order}
    for mode in ("raw","select","cal-fixed","cal-cascade"):
        scores=[]
        for r in rows:
            ms=r["margins"]
            if mode.startswith("cal"):
                vals=[]
                for s in range(3):
                    b=sum(ms[s]>=e for e in [0,.25,.5,1,1.5,2,3,4])
                    k=f"{int(r['base'][2]!=0)}:{b}"
                    stats=cal["cascade" if mode=="cal-cascade" else "fixed"][s]
                    count,total=stats["bins"].get(k,[0,0])
                    vals.append(-(total+10*stats["sum"]/stats["n"])/(count+10))
            else:vals=ms if mode=="raw" else [ms[0],float("inf"),float("inf")]
            rank,slot=min((v,s) for s,v in enumerate(vals))
            scores.append((rank,r["idx"],slot))
        ranks[mode]=[[i,s] for _,i,s in sorted(scores)]
    return {f"{mode}/{b}":order[:len(rows)*b//100] for mode,order in ranks.items() for b in (25,50)}
def check_plans(rows,cal,submitted):
    expected=independent_plans(rows,cal)
    assert submitted==expected
    return expected

def variants(row):
    b=row["base"];g=row["gold"]
    fix=[b]+[b[:k]+[g[k]]+b[k+1:] for k in range(3)]
    return fix+[[row["cascade_select"],b[1],g[2]]]
def audit_row(db,x,row,model):
    assert row["idx"]==x["idx"] and row["table_hash"]==m.sha(x["table"]) and row["gold"]==x["gold"]
    assert sqlanswer(db,x,row["gold"])==row["gold_answer"]
    assert len(row["base"])==len(row["margins"])==3
    if row["base"][2]==row["gold"][2]:assert row["cascade_select"]==row["base"][0]
    else:
        independently_selected=int(model["select"].decision_function(m.selectfeatures(x,row["gold"][2])).argmax())
        assert independently_selected==row["cascade_select"]
    vs=variants(row)
    assert [sqlanswer(db,x,v) for v in vs]==row["answer_hashes"]
def summarize(rows,plans):
    selects={p:dict(v) for p,v in plans.items()};out={}
    for p in ["unreviewed"]+list(plans):
        s=dict(total=len(rows),logical=0,execution=0,false_execution=0,accepted=0,asks=0,slot_asks=[0,0,0],gains=0,regressions=0)
        for row in rows:
            slot=selects.get(p,{}).get(row["idx"],-1)
            if slot>=0:s["asks"]+=1;s["slot_asks"][slot]+=1
            i=0 if slot==-1 else 4 if p.startswith("cal-cascade") and slot==2 else slot+1
            q=variants(row)[i];a=row["answer_hashes"][i];g=row["gold"]
            exact=q==g;correct=a is not None and a==row["gold_answer"]
            s["logical"]+=exact;s["execution"]+=correct;s["false_execution"]+=correct and not exact;s["accepted"]+=a is not None
            s["gains"]+=exact and row["base"]!=g;s["regressions"]+=not exact and row["base"]==g
        out[p]=s
    return out
def main(path,dest):
    ts=time.perf_counter();r=json.loads(Path(path).read_text())
    assert hashlib.sha256(Path("datafiles/test.parquet").read_bytes()).hexdigest()==r["test_sha"]
    assert hashlib.sha256(Path("model.pkl").read_bytes()).hexdigest()==EXPECTED
    model=pickle.loads(Path("model.pkl").read_bytes())
    xs,meta=read_new("datafiles/test.parquet");assert meta==r["meta"] and len(xs)==len(r["rows"])
    # Recompute frozen predictions, verify all margins. SQL itself is separate.
    ag=model["agg"].decision_function([x["question"] for x in xs])
    db=sqlite3.connect(":memory:")
    for x,row,a in zip(xs,r["rows"],ag):
        scores=model["where"].decision_function(x["cf"]);c,cm=m.argmax(scores)
        s,sm=m.argmax(model["select"].decision_function(m.selectfeatures(x,c)))
        aidx,am=m.argmax(a)
        assert row["base"]==[s,int(model["agg"].classes_[aidx]),c] and row["margins"]==[sm,am,cm]
        audit_row(db,x,row,model)
    plans=check_plans(r["rows"],r["frozen"]["calibration"],r["plans"])
    assert summarize(r["rows"],plans)==r["summary"]
    assert sum(sum(a!=b for a,b in zip(row["base"],row["gold"]))==1 for row in r["rows"])==r["single_slot_errors"]
    base=r["rows"][0];x=xs[0]
    mutations=[lambda q:q.__setitem__("idx",-1),lambda q:q.__setitem__("table_hash","wrong"),
               lambda q:q.__setitem__("gold_answer","wrong"),lambda q:q["answer_hashes"].__setitem__(0,"wrong"),
               lambda q:q.__setitem__("cascade_select",-1),lambda q:q["gold"].__setitem__(0,-1),
               lambda q:q["answer_hashes"].pop()]
    rejected=0
    for mut in mutations:
        b=copy.deepcopy(base);mut(b)
        try:audit_row(db,x,b,model)
        except (AssertionError,ValueError,TypeError,IndexError):rejected+=1
    assert rejected==len(mutations)
    bad=copy.deepcopy(plans);bad["raw/25"][0][1]=99
    try:check_plans(r["rows"],r["frozen"]["calibration"],bad)
    except AssertionError:rejected+=1
    assert rejected==8
    out={"rows":len(xs),"typed_counterfactuals":len(xs)*5,"policy_decisions":len(xs)*11,"corruptions_rejected":rejected,"audit_seconds":time.perf_counter()-ts}
    Path(dest).write_text(json.dumps(out,indent=2)+"\n");print(out)
if __name__=="__main__":main(*sys.argv[1:])
