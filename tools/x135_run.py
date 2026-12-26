import argparse,copy,hashlib,json,multiprocessing,pathlib,resource,shutil,sqlite3,subprocess,sys,time
from runtime import evidence_archive as archive,async_review,repair_advisory as adv,evidence_workbench as wb

def run(assets,receipt,summary,out):
    start=time.perf_counter();out.mkdir(parents=True,exist_ok=True)
    payload,raw_bytes=adv.bundle(assets);a=adv.VerifiedPlans(receipt,summary,payload)
    path=out/"archive.db";archive.initialize(path)
    cases=[i for i in range(216) if i%8 in (0,1)];assert len(cases)==54
    outcomes={};late=[];exit_codes=[]
    def record(result):
        k=result["outcome"];outcomes[k]=outcomes.get(k,0)+1
        return k
    def emit(eid,event,**kw):return record(archive.dispatch(path,eid,event,**kw))
    def submit(case,stage,ticket):
        return record(a.approve(path,case,stage,a.draft(case,stage),ticket+"-result",ticket))
    for stage in range(1,9):
        assert emit(f"configure-{stage}",dict(op="configure",stage=stage,cap=54,required=1))=="configured"
        delayed=[]
        for pos,case in enumerate(cases):
            event=a.event(case,stage);claim=a.draft(case,stage);tag=f"{case}-{stage}";missing=stage==8 and pos%5==0
            kw=dict(claim=claim,evidence=None if missing else payload,provenance="X134 independent wheel audit and X133 raw source snapshot")
            ev=dict(op="observe",**event)
            if stage==1 and pos in (0,1):
                process=multiprocessing.Process(target=archive.dispatch,args=(path,tag+"-observe",ev),kwargs=kw|{"crash":"before" if pos==0 else "after"})
                process.start();process.join(15);exit_codes.append(process.exitcode)
                assert process.exitcode==(73 if pos==0 else 74)
            assert emit(tag+"-observe",ev,**kw)==("observed-unavailable" if missing else "observed-verified")
            if missing:
                assert emit(tag+"-request",dict(op="request",**event))=="requested"
                if pos%2==1:continue
                assert emit(tag+"-recover",ev,**(kw|{"evidence":payload}))=="observed-verified"
            ticket=tag+"-ticket";assignment=dict(op="assign",**event,ticket=ticket,group="A")
            assert emit(ticket,assignment)=="assigned"
            if stage<8 and pos%7==0:delayed.append((case,stage,ticket))
            else:
                assert submit(case,stage,ticket)=="published"
                if pos==1:
                    assert emit(ticket,assignment)=="assigned"
                    assert submit(case,stage,ticket)=="published"
        for case,earlier,ticket in late:assert submit(case,earlier,ticket)=="stale-result"
        late=delayed
    # Non-mutating hostile adapter checks; direct publish is invalid and retained in journal.
    case=cases[1];stage=8;claim=a.draft(case,stage);ticket=f"{case}-{stage}-ticket"
    draft=json.loads(claim);draft["proof"]["scope"]["goal"]["requests"]="bogus"
    controls={"wrong_goal":a.approve(path,case,stage,adv.canonical(draft),"bad-goal",ticket)["outcome"]=="unverified-draft"}
    draft=json.loads(claim);draft["proof"]["result"]["changes"]+=1
    controls["wrong_plan"]=a.approve(path,case,stage,adv.canonical(draft),"bad-plan",ticket)["outcome"]=="unverified-draft"
    draft=json.loads(claim);draft["proof"]["scope_hash"]="0"*64
    controls["wrong_scope_digest"]=a.approve(path,case,stage,adv.canonical(draft),"bad-scope",ticket)["outcome"]=="unverified-draft"
    # Known verified but unselected case must not authorize nonexistent scope.
    unseen=2;controls["unknown_case"]=a.approve(path,unseen,stage,a.draft(unseen,stage),"unknown","unknown")["outcome"]=="unverified-scope"
    controls["direct_publish"]=emit("direct-publish",dict(op="publish",**a.event(case,stage)))=="invalid-op"
    try:adv.VerifiedPlans(receipt,summary,payload+b"junk")
    except ValueError:controls["altered_bundle"]=True
    else:controls["altered_bundle"]=False
    # On independent DB copies, mutate/delete exactly the bound source object.
    for mode in ("delete","mutate"):
        target=out/(mode+".db");shutil.copyfile(path,target)
        with sqlite3.connect(target) as db:
            if mode=="delete":db.execute("DELETE FROM objects WHERE digest=?",(a.expected,))
            else:db.execute("UPDATE objects SET data=? WHERE digest=?",(b"corrupt",a.expected))
        report=adv.view(target,a.event(case,stage)["case"])
        controls[mode]=report["state"]=="archive-corrupt" and report["publication"] is None and "draft" not in report
    cli={}
    for label,extra in (("current",[]),("historical",["--goal","1","--revision","1"])):
        text=subprocess.check_output([sys.executable,"-m","runtime.repair_advisory",str(path),a.event(case,stage)["case"],*extra])
        report=json.loads(text);cli[label]=report["historical"]==(label=="historical") and report["state"]=="published" and report["draft"]["stage"]==(1 if label=="historical" else 8)
    state=async_review.snapshot(path);man=archive.archive_manifest(path)
    x=dict(outcomes=outcomes,exit_codes=exit_codes,controls=controls,cli=cli,source_bytes=raw_bytes,bundle_bytes=len(payload),bundle_hash=a.expected,
        archive_manifest_sha256=adv.sha(adv.canonical(man)),authority_sha256=adv.sha(adv.canonical(state)),journal_attempts=len(man["journal"]),objects=len(man["objects"]))
    (out/"receipt.json").write_bytes(adv.canonical(x)+b"\n")
    (out/"timing.json").write_text(json.dumps(dict(wall_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,db_bytes=path.stat().st_size),indent=2)+"\n")
    print(json.dumps(x,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("receipt",type=pathlib.Path);p.add_argument("summary",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);a=p.parse_args();run(a.assets,a.receipt,a.summary,a.out)
