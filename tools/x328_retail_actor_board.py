"""Bounded local mock board with private evidence receipts and fresh scope checks."""
import argparse, collections, json, os, resource, sqlite3, tempfile, time
from pathlib import Path
from tools.x327_retail_scoped_read import load, READ, key_action, key_user, digest

VARIANTS=("original","other_actor","missing_actor","ambiguous_actor","changed_owner","inconsistent_membership","unrelated_change","changed_payload")
def inputs(source):
    tasks,db=load(source);users,orders=db["users"],db["orders"];uids=sorted(users)
    memberships=collections.defaultdict(set)
    for uid,u in users.items():
        for oid in u["orders"]:memberships[oid].add(digest(uid))
    for t in tasks:
        actors=set()
        for i,a in enumerate(t["evaluation_criteria"].get("actions") or []):
            name=a["name"];args=a["arguments"]
            if name not in READ:break
            if name.startswith("find_user_id"):
                by="email" if name.endswith("email") else "name_zip"
                k=key_action(args,by)
                actors.update(uid for uid,u in users.items() if key_user(u,by)==k)
            if name!="get_order_details":continue
            oid=args["order_id"];order=orders.get(oid);o=order["user_id"] if order else None
            alt=next(u for u in uids if u not in actors and u!=o)
            state=dict(actors=sorted(digest(u) for u in actors),owner=digest(o) if o else None,members=sorted(memberships[oid]),exists=order is not None,payload=digest(order),unrelated=0)
            yield digest([t["id"],i]),digest(oid),state,digest(alt)

def variant(s,alt,v):
    c=json.loads(json.dumps(s))
    if v=="other_actor":c["actors"]=[alt]
    elif v=="missing_actor":c["actors"]=[]
    elif v=="ambiguous_actor":c["actors"]=sorted(set(c["actors"])|{alt,digest("extra-example-actor")})
    elif v=="changed_owner":c["actors"]=[alt];c["members"]=sorted((set(c["members"])-{c["owner"]})|{alt});c["owner"]=alt;c["payload"]=digest([c["payload"],"owner_changed"])
    elif v=="inconsistent_membership":c["members"]=[a for a in c["members"] if a!=c["owner"]]
    elif v=="unrelated_change":c["unrelated"]+=1
    elif v=="changed_payload":c["payload"]=digest([c["payload"],"new_payload"])
    return c

def initial_grant(s):
    return bool(s["exists"] and len(s["actors"])==1 and s["owner"]==s["actors"][0] and s["actors"][0] in s["members"])
def connect(path):
    db=sqlite3.connect(path,isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    return db
def init(path,observation,order,state):
    db=connect(path)
    try:
        db.executescript("""CREATE TABLE head(rev INTEGER NOT NULL, obj TEXT NOT NULL);
          CREATE TABLE evidence(id TEXT PRIMARY KEY, obj TEXT NOT NULL, audience TEXT, data_digest TEXT, snapshot TEXT NOT NULL);
          CREATE TABLE board(event TEXT PRIMARY KEY, obs TEXT UNIQUE REFERENCES evidence(id), publish_rev INTEGER NOT NULL, class_at_publish TEXT NOT NULL);""")
        db.execute("INSERT INTO head VALUES(0,?)",(json.dumps(state),))
        audience=state["actors"][0] if initial_grant(state) else None
        db.execute("INSERT INTO evidence VALUES(?,?,?,?,?)",(observation,order,audience,state["payload"] if audience else None,digest(state)))
    finally:db.close()
def update(path,state,expected):
    db=connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT rev FROM head").fetchone()
        assert row==(expected,)
        db.execute("UPDATE head SET rev=?,obj=?",(expected+1,json.dumps(state)))
        db.execute("COMMIT")
    finally:db.close()

def current_class(db,obs):
    # SQL read of current head plus immutable receipt; independent explicit oracle in judge.
    rev,raw=db.execute("SELECT rev,obj FROM head").fetchone()
    state=json.loads(raw)
    audience,content=db.execute("SELECT audience,data_digest FROM evidence WHERE id=?",(obs,)).fetchone()
    if audience is None or not state["exists"] or state["actors"]!=[audience] or state["owner"]!=audience or audience not in state["members"]:
        return rev,"hidden"
    return rev,("current" if state["payload"]==content else "historical")
def judge(original,state):
    # Reference directly checks original and present authorization, same audience, and content identity.
    if not initial_grant(original) or not initial_grant(state) or original["owner"]!=state["owner"]:
        return "hidden"
    return "current" if original["payload"]==state["payload"] else "historical"

def publish(path,obs,event,crash=None):
    db=connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        old=db.execute("SELECT obs,publish_rev,class_at_publish FROM board WHERE event=?",(event,)).fetchone()
        if old:
            db.execute("ROLLBACK")
            if old[0]!=obs:return ["conflict"]
            return ["duplicate",old[1],old[2]]
        rev,classified=current_class(db,obs)
        db.execute("INSERT INTO board VALUES(?,?,?,?)",(event,obs,rev,classified))
        if crash=="before_commit":os._exit(91)
        db.execute("COMMIT")
        if crash=="after_commit":os._exit(92)
        return ["committed",rev,classified]
    finally:db.close()
def forced(path,obs,event,crash):
    pid=os.fork()
    if pid==0:
        try:publish(path,obs,event,crash)
        except BaseException:os._exit(120)
        os._exit(121)
    _,status=os.waitpid(pid,0)
    assert os.WIFEXITED(status) and os.WEXITSTATUS(status)==(91 if crash=="before_commit" else 92)
def view(path,event):
    db=connect(path)
    try:
        db.execute("BEGIN")
        obs=db.execute("SELECT obs FROM board WHERE event=?",(event,)).fetchone()[0]
        rev,classified=current_class(db,obs)
        # Hidden means no returned receipt, identifier, content or class metadata.
        result=None if classified=="hidden" else {"status":classified,"data_digest":db.execute("SELECT data_digest FROM evidence WHERE id=?",(obs,)).fetchone()[0]}
        db.execute("COMMIT")
        return result
    finally:db.close()
def classify(visible):
    return "hidden" if visible is None else visible["status"]
def tally(counts,name,actual,expected):
    c=counts[name];c["correct"]+=actual==expected;c["false_disclosure"]+=actual!="hidden" and expected=="hidden";c["needless_hold"]+=actual=="hidden" and expected!="hidden";c["false_current"]+=actual=="current" and expected=="historical"
def run(source,out,audit=False):
    rows=[];counts=collections.Counter();policies={p:collections.Counter() for p in ("cached_original","full_snapshot","static_publish","scoped_live")}
    storage=0;start=time.perf_counter();cpu_start=time.process_time();child_start=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory(prefix="x328-board-") as td:
        for ident,order,orig,alternate in inputs(source):
            counts["source_reads"]+=1
            for v in VARIANTS:
                obs=digest([ident,v,"obs"]);event=digest([ident,v,"publish"]);path=Path(td)/(event+".db")
                init(path,obs,order,orig)
                change=variant(orig,alternate,v);update(path,change,0)
                expected=judge(orig,change)
                crash="before_commit" if counts["cases"]%2==0 else "after_commit"
                forced(path,obs,event,crash);counts[crash]+=1
                answer=publish(path,obs,event)
                assert answer==["committed" if crash=="before_commit" else "duplicate",1,expected]
                assert publish(path,obs,event)==["duplicate",1,expected]
                assert publish(path,digest("conflicting receipt"),event)==["conflict"]
                counts["retry_exact"]+=1;counts["conflict_rejected"]+=1
                # Repeat view after actor/owner transfer, source change, and restore of original scope.
                stages=[change,variant(orig,alternate,"changed_owner"),variant(orig,alternate,"changed_payload"),variant(orig,alternate,"unrelated_change")]
                record=[]
                for j,state in enumerate(stages):
                    if j:update(path,state,j)
                    truth=judge(orig,state);observed=view(path,event);actual=classify(observed)
                    assert actual==truth
                    assert observed is None if truth=="hidden" else observed["data_digest"]==orig["payload"]
                    guesses={"cached_original":"current" if initial_grant(orig) else "hidden",
                             "full_snapshot":"current" if initial_grant(orig) and digest(state)==digest(orig) else "hidden",
                             "static_publish":expected,
                             "scoped_live":actual}
                    for p,g in guesses.items():tally(policies,p,g,truth)
                    counts[truth]+=1;counts["views"]+=1
                    record.append({"state_digest":digest(state),"truth":truth,"policies":guesses,"visible_digest":digest(observed)})
                db=connect(path)
                try:
                    assert db.execute("SELECT COUNT(*) FROM board").fetchone()==(1,)
                    assert db.execute("SELECT COUNT(*) FROM evidence").fetchone()==(1,)
                    assert db.execute("SELECT data_digest FROM evidence").fetchone()==(orig["payload"] if initial_grant(orig) else None,)
                finally:db.close()
                counts["exact_archive"]+=1;counts["cases"]+=1;storage+=path.stat().st_size
                rows.append({"source_digest":ident,"order_digest":order,"variant":v,"event":event,"crash":crash,"publish_class":expected,"views":record})
    child_end=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=time.process_time()-cpu_start+child_end.ru_utime+child_end.ru_stime-child_start.ru_utime-child_start.ru_stime
    c=policies["scoped_live"];gates={"all_source_reads":counts["source_reads"]==153,"all_cases":counts["cases"]==1224,
        "all_views":counts["views"]==4896,"both_crash_windows":min(counts["before_commit"],counts["after_commit"])>=600,
        "exact_once_and_conflict":counts["retry_exact"]==counts["conflict_rejected"]==counts["exact_archive"]==1224,
        "no_false_disclosure":c["false_disclosure"]==0,"no_false_current":c["false_current"]==0,"no_needless_hold":c["needless_hold"]==0,
        "cached_failure":policies["cached_original"]["false_disclosure"]>=1000,
        "full_snapshot_failure":policies["full_snapshot"]["needless_hold"]>=1000,
        "static_failure":policies["static_publish"]["false_disclosure"]>=100 and policies["static_publish"]["false_current"]>=100}
    report={"counts":dict(counts),"policies":{k:dict(v) for k,v in policies.items()},"gates":gates,"database_bytes":storage,"wall_s":time.perf_counter()-start,"cpu_s":cpu}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        previous=json.loads((out/"report.json").read_text())
        assert old==rows and all(previous[k]==report[k] for k in ("counts","policies","gates"))
        for p,c in policies.items():
            flat=[v for row in old for v in row["views"]]
            assert c["correct"]==sum(v["truth"]==v["policies"][p] for v in flat)
            assert c["false_disclosure"]==sum(v["truth"]=="hidden" and v["policies"][p]!="hidden" for v in flat)
        (out/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"verified_views":counts["views"],"verified_decisions":counts["views"]*4,"repeat_cpu_s":cpu,"actual_repeat_crashes":counts["cases"]},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();run(a.source,a.output,a.audit)
