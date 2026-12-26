"""Independent SQLite journal and authority oracle. Does not import experiment implementation."""
import argparse,collections,copy,hashlib,json,sqlite3
from decimal import Decimal
from pathlib import Path
SCENARIOS=["unchanged","unrelated","value","same_value_revision","missing","conflict","revoked","publish_then_update","stale_cas","toctou"]
CRASHES=["before_commit","before_commit_then_update","after_commit_then_update"]
POLICIES=("cached","epoch","scope")
def digest(x):return hashlib.sha256(json.dumps(x,separators=(",",":"),sort_keys=True).encode()).hexdigest()
def check(ok,m):
    if not ok:raise ValueError(m)
def key_for(e):
    p=e["request"]
    return digest(dict(cik=p["cik"],accn=p["accn"],filed=p["filed"],start=p["start"],end=p["end"],roles=p["roles"]))
def expected_change(e,operation):
    if operation=="revoked":return None
    c=copy.deepcopy(e);req=c["request"]
    s=digest(["synthetic-source-revision",req["snapshot"],operation])
    req["snapshot"]=s;req.pop("id");req["id"]=digest(req)
    for k in c["roles"]:
        for x in c["roles"][k]:x["snapshot"]=s
    first=sorted(k for k in c["roles"] if c["roles"][k])[0]
    if operation=="missing":del c["roles"][first][:]
    if operation=="value":
        row=c["roles"][first][0];row["value"]=str(Decimal(row["value"])+Decimal(1))
    if operation=="conflict":
        r=dict(c["roles"][first][0]);r["value"]=str(Decimal(r["value"])+Decimal(1));r["id"]+="_synthetic_conflict";r["ordinal"]+=10**6;c["roles"][first].append(r)
    ok=not any(len(set(x["value"] for x in c["roles"][q]))!=1 for q in req["roles"])
    return [digest(c),int(ok)]
def inspect_actual(path):
    db=sqlite3.connect(f"file:{path}?mode=ro",uri=True)
    tables=("meta","leaf","journal","receipts","effects")
    out={table:[list(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY 1")] for table in tables}
    # Direct DB integrity check, not just receipt summary.
    check(db.execute("PRAGMA integrity_check").fetchone()==("ok",),"sqlite integrity")
    db.close();return out
def audit_case(case,mapping,envs,keys,path,actual=None):
    key,mode,scenario=case["key"],case["mode"],case["scenario"]
    other=next(k for k in keys if k!=key)
    d=mapping[key][0]
    intent=digest([key,d,"publication"])
    check(case["intent"]==intent and case["expected_digest"]==d,"intent")
    # Independent expected sequence; no calls into candidate.
    if scenario in ("unchanged","before_commit"):trans=[]
    elif scenario=="unrelated":trans=[(other,"value",0,True)]
    elif scenario=="stale_cas":trans=[(other,"value",0,True),(key,"value",0,False)]
    else:
        kind=scenario if scenario in ("value","same_value_revision","missing","conflict","revoked") else "value"
        trans=[(key,kind,0,True)]
    states=[copy.deepcopy(mapping)];journals=[];t_expected=[]
    for k,kind,expect,committed in trans:
        new=expected_change(envs[k],kind);t_expected.append({"key":k,"kind":kind,"expected":expect,"new":new,"committed":committed})
        if not committed:continue
        prior=states[-1];now=copy.deepcopy(prior)
        if new is None:now.pop(k)
        else:now[k]=new
        journals.append([len(states),digest(prior),digest(now),k,prior[k][0],new[0] if new else None,new[1] if new else None])
        states.append(now)
    check(case["transitions"]==t_expected,"transition sequence")
    current=states[-1];generation=len(states)-1
    historical=scenario in ("publish_then_update","after_commit_then_update")
    effect_gen=0 if historical else generation
    authentic=states[effect_gen].get(key)==[d,1]
    allow=historical or mode=="cached" or (authentic and (mode=="scope" or generation==0))
    if scenario=="publish_then_update":calls=["PUBLISHED","HISTORICAL"]
    elif scenario=="after_commit_then_update":calls=["HISTORICAL"]
    else:calls=["PUBLISHED" if allow else "HOLD"]
    code=72 if scenario=="after_commit_then_update" else 71 if scenario in ("before_commit","before_commit_then_update") else None
    check(case["calls"]==calls and case["exit_code"]==code,"call or process outcomes")
    receipt=[[intent,key,d,effect_gen,digest(states[effect_gen])]] if allow else []
    oracle={"meta":[[generation,digest(current)]],"leaf":[[k,*v] for k,v in sorted(current.items())],"journal":journals,"effects":receipt,"receipts":receipt}
    observed=actual if actual is not None else inspect_actual(path)
    check(case["db"]==observed==oracle,"durable database/journal mismatch")
    return {"correct_publications":int(allow and authentic),"stale_publications":int(allow and not authentic),"holds":int(not allow),
            "false_holds":int(not allow and authentic),"historical_retries":int(historical),"actual_process_exits":int(code is not None),
            "duplicate_effects":max(0,len(observed["effects"])-1),"false_current_validity":int(historical and calls[-1]!="HISTORICAL"),
            "stale_cas_rejections":int(scenario=="stale_cas")}
def census(cases,keys):
    actual=collections.Counter((c["mode"],c["key"],c["scenario"]) for c in cases)
    expected=collections.Counter((m,k,s) for m in POLICIES for k in keys for s in SCENARIOS+(CRASHES if k in keys[:8] else []))
    check(actual==expected,"case census")
def main(a):
    bundle=json.loads(a.bundle.read_bytes());registry=json.loads(a.registry.read_bytes())
    check(hashlib.sha256(a.registry.read_bytes()).hexdigest()==a.root,"registry trust")
    envs={key_for(e):e for e in bundle.values()}
    mapping={key:[registry[e["request"]["id"]],int(all(len(set(x["value"] for x in e["roles"][q]))==1 for q in e["request"]["roles"]))] for key,e in envs.items()}
    check(all(digest(e)==mapping[k][0] for k,e in envs.items()),"leaf digest")
    x=json.loads(a.result.read_bytes());check(x["initial"]==mapping,"initial trusted registry")
    t=json.loads(a.receipts.read_text())["receipts"]
    keys=sorted(key_for(bundle[e["request"]["id"]]) for e in t if e["decisions"]["complete"])
    cases=x["cases"];census(cases,keys)
    totals=collections.defaultdict(collections.Counter)
    for i,c in enumerate(cases):
        totals[c["mode"]].update(audit_case(c,mapping,envs,keys,a.outdir/f"{i:04d}.sqlite"))
    controls=0
    for mode in range(6):
        if mode in (0,1):
            corrupted=list(cases)
            if mode==0:corrupted.pop()
            else:corrupted.append(cases[0])
            try:census(corrupted,keys)
            except ValueError:controls+=1
        else:
            idx=next(i for i,c in enumerate(cases) if c["scenario"]=="publish_then_update")
            b=copy.deepcopy(cases[idx]);actual=inspect_actual(a.outdir/f"{idx:04d}.sqlite")
            if mode==2:b["db"]["effects"][0][3]=999
            if mode==3:b["calls"][-1]="PUBLISHED"
            if mode==4:b["transitions"][0]["new"][0]="wrong"
            if mode==5:b["db"]["journal"][0][2]="wrong"
            try:audit_case(b,mapping,envs,keys,a.outdir/f"{idx:04d}.sqlite",actual)
            except ValueError:controls+=1
    check(controls==6,"negative control")
    return {"cases":len(cases),"totals":{m:dict(v) for m,v in totals.items()},"controls_rejected":controls,"db_integrity_checks":len(cases),
            "receipt_sha256":hashlib.sha256(a.result.read_bytes()).hexdigest()}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("bundle",type=Path);p.add_argument("registry",type=Path);p.add_argument("root");p.add_argument("receipts",type=Path);p.add_argument("outdir",type=Path);p.add_argument("result",type=Path)
    print(json.dumps(main(p.parse_args()),indent=2,sort_keys=True))
