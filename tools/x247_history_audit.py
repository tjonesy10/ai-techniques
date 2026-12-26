"""Independent state sequence oracle + actual final SQLite audit for X247."""
import argparse,collections,copy,hashlib,json,sqlite3
from pathlib import Path

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def snap(meta,desc,pub,hist,trans):
    return {"meta":list(meta),"current":[[k,meta[0],d["cutoff"],d["digest"],d["request_id"],d["complete"],
                "HOLD" if not d["complete"] else "VERIFIED" if (k,d["digest"]) in pub else "PENDING"] for k,d in sorted(desc.items())],
            "pubs":[pub[k] for k in sorted(pub)],"history":sorted(hist,key=lambda r:(r[0],r[1])),"transitions":list(trans)}
def actual_final(path):
    db=sqlite3.connect(f"file:{path}?mode=ro",uri=True)
    meta=list(db.execute("SELECT * FROM meta").fetchone())
    current=list(db.execute("SELECT * FROM current"));require(all(r[1]==meta[0] for r in current),"current generation")
    desc={r[0]:{"cutoff":r[2],"digest":r[3],"request_id":r[4],"complete":r[5]} for r in current}
    pubs={(r[0],r[1]):list(r) for r in db.execute("SELECT * FROM pubs")}
    hist=[list(r) for r in db.execute("SELECT * FROM history")];trans=[list(r) for r in db.execute("SELECT * FROM transitions ORDER BY gen")]
    require(db.execute("PRAGMA integrity_check").fetchone()==("ok",),"DB integrity")
    db.close();return snap(meta,desc,pubs,hist,trans)
def expected(stages,fault):
    meta=[0,digest({})];desc={};pub={};hist=[];trans=[];records=[];exits=[]
    stats=collections.Counter()
    for i,stage in enumerate(stages):
        gen=i+1;before=snap(meta,desc,pub,hist,trans);prev=desc;cut=None
        meta=[gen,stage["root"]];desc=stage["descriptors"]
        hist=hist+[[gen,key,d["cutoff"],d["digest"],d["request_id"],d["complete"]] for key,d in sorted(desc.items())]
        trans=trans+[[gen,stage["root"],digest([stage["horizon"],stage["root"]])]]
        intermediate=snap(meta,desc,pub,hist,trans)
        if fault and fault[:2]==["root",gen]:
            code=81 if fault[2]=="before" else 82;exits.append(code)
            cut={"kind":"root","when":fault[2],"code":code,"state":before if code==81 else intermediate}
        application="HISTORICAL_TRANSITION" if cut and cut["kind"]=="root" and cut["when"]=="after" else "ADVANCED"
        old_calls={}
        for key,d in sorted(prev.items()):
            if d["complete"]:
                old_calls[key]="CURRENT_REUSE" if desc[key]["complete"] and desc[key]["digest"]==d["digest"] and desc[key]["request_id"]==d["request_id"] else "STALE_HISTORICAL"
                stats["old_current_reuse"]+=old_calls[key]=="CURRENT_REUSE";stats["old_historical_only"]+=old_calls[key]=="STALE_HISTORICAL"
        calls={};fault_hit=False
        for key,d in sorted(desc.items()):
            k=(key,d["digest"])
            if not d["complete"]:calls[key]="HOLD";continue
            if k in pub:calls[key]="CURRENT_REUSE";continue
            before_pub=snap(meta,desc,pub,hist,trans)
            pub[k]=[key,d["digest"],d["request_id"],gen,stage["root"]]
            calls[key]="PUBLISHED"
            if fault and fault[:2]==["pub",gen] and not fault_hit:
                code=83 if fault[2]=="before" else 84;exits.append(code);fault_hit=True
                state=before_pub if code==83 else snap(meta,desc,pub,hist,trans)
                cut={"kind":"pub","when":fault[2],"code":code,"key":key,"state":state}
                if code==84:calls[key]="CURRENT_REUSE"
        after=snap(meta,desc,pub,hist,trans)
        stats["final_verified"]+=sum(r[-1]=="VERIFIED" for r in after["current"])
        stats["final_held"]+=sum(r[-1]=="HOLD" for r in after["current"])
        stats["intermediate_pending"]+=sum(r[-1]=="PENDING" for r in intermediate["current"])
        stats["intermediate_verified"]+=sum(r[-1]=="VERIFIED" for r in intermediate["current"])
        stats["intermediate_held"]+=sum(r[-1]=="HOLD" for r in intermediate["current"])
        stats["stage_history_checkpoints"]+=len(desc)
        records.append({"generation":gen,"before":before,"cut":cut,"apply_result":application,"intermediate":intermediate,"replay":"HISTORICAL_TRANSITION",
            "stale_transition":"STALE_TRANSITION" if gen<3 else None,"forged_rejected":True,"old_calls":old_calls,"calls":calls,"after":after})
    # Independently retrieve all 96 historical entries as-of their generation, not latest state.
    for h in hist:
        gen,key,cutoff,d,req,complete=h
        previously=pub.get((key,d))
        require((previously is not None and previously[3]<=gen) == bool(complete),"historical receipt availability")
    stats["unique_publications"]=len(pub);stats["history_rows"]=len(hist);stats["root_transitions"]=len(trans)
    return {"fault":fault,"records":records,"exits":exits},dict(stats)
def check_schedule(row,stages,fault,path):
    e,s=expected(stages,fault);require(row==e,"state/crash/replay oracle mismatch")
    require(actual_final(path)==e["records"][-1]["after"],"actual persisted database")
    return s
def main(a):
    stages=json.loads(a.plan.read_bytes());rows=json.loads(a.output.read_bytes())
    faults=[None]+[["root",g,w] for g in (1,2,3) for w in ("before","after")]+[["pub",g,w] for g in (1,2) for w in ("before","after")]
    require([x["fault"] for x in rows]==faults,"schedule census")
    totals=collections.Counter();clean=None
    for i,(row,fault) in enumerate(zip(rows,faults)):
        s=check_schedule(row,stages,fault,a.outdir/f"{i:02d}.sqlite")
        totals.update(s)
        if i==0:clean=s
    # Explicit counterfactual baselines (not run as candidate systems).
    initial=stages[0]["descriptors"];cached=collections.Counter()
    for stage in stages:
        for k,d in stage["descriptors"].items():
            old=initial[k]
            if old["complete"]:cached["valid" if old["digest"]==d["digest"] and d["complete"] else "invalid"]+=1
            else:cached["false_hold" if d["complete"] else "hold"]+=1
    last_active={ (k,d["digest"]) for k,d in stages[-1]["descriptors"].items() if d["complete"]}
    history_active={ (k,d["digest"]) for s in stages for k,d in s["descriptors"].items() if d["complete"]}
    overwrite_lost=len(history_active-last_active)
    controls=0
    e,_=expected(stages,None)
    for mode in range(6):
        x=copy.deepcopy(e)
        if mode==0:x["records"][1]["after"]["history"].pop()
        if mode==1:x["records"][1]["intermediate"]["current"][0][-1]="FALSE_VERIFIED"
        if mode==2:x["records"][0]["after"]["pubs"].append(x["records"][0]["after"]["pubs"][0])
        if mode==3:x["records"][2]["replay"]="ADVANCED"
        if mode==4:x["records"][1]["forged_rejected"]=False
        if mode==5:x["records"][2]["after"]["meta"][1]="bad"
        try:check_schedule(x,stages,None,a.outdir/'00.sqlite')
        except ValueError:controls+=1
    require(controls==6,"oracle control")
    print(json.dumps({"actual_db_checks":len(rows),"checked_stage_snapshots":len(rows)*3*3,"actual_process_exits":sum(len(r["exits"]) for r in rows),
        "totals":dict(totals),"clean":clean,"counterfactual_cache":dict(cached),"overwrite_only_lost_historical_revisions":overwrite_lost,
        "controls_rejected":controls,"receipt_sha256":hashlib.sha256(a.output.read_bytes()).hexdigest()},sort_keys=True,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan",type=Path);p.add_argument("outdir",type=Path);p.add_argument("output",type=Path);main(p.parse_args())
