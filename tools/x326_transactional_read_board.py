"""Atomic mock research board publication + live revalidation; no actual messages."""
import argparse,collections,json,os,sqlite3,tempfile,time,resource
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import *
from tools.x321_bfcl_durable_world import restore,connect
from tools.x324_bfcl_dependency_invalidation import scoped_signature,reference_from_flat
from tools.x325_bfcl_async_read_publication import traces, DELAYS

def enc(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))

def init(path,observation,initial):
    with connect(path) as db:
        db.executescript("""CREATE TABLE head(id INTEGER PRIMARY KEY CHECK(id=1), rev INTEGER, snapshot TEXT);
            CREATE TABLE observations(id TEXT PRIMARY KEY, op TEXT, args TEXT, signature TEXT, observed_result TEXT, observed_rev INTEGER);
            CREATE TABLE board(id TEXT PRIMARY KEY, observed_id TEXT UNIQUE, publish_rev INTEGER, current_at_publish INTEGER);
        """)
        db.execute("INSERT INTO head VALUES(1,0,?)",(enc(initial),))
        db.execute("INSERT INTO observations VALUES(?,?,?,?,?,?)",observation)

def move_head(path,state,expect_rev):
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        current=db.execute("SELECT rev FROM head WHERE id=1").fetchone()[0]
        assert current==expect_rev
        db.execute("UPDATE head SET rev=?,snapshot=? WHERE id=1",(expect_rev+1,enc(state)))
        db.execute("COMMIT")

def check(db,obs_id):
    rev,snapshot=db.execute("SELECT rev,snapshot FROM head").fetchone()
    op,args,sig=db.execute("SELECT op,args,signature FROM observations WHERE id=?",(obs_id,)).fetchone()
    current=scoped_signature(restore(json.loads(snapshot)),op,json.loads(args))==sig
    return rev,current

def publish(path,obs_id,event_id,crash=None):
    db=connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        old=db.execute("SELECT observed_id,publish_rev,current_at_publish FROM board WHERE id=?",(event_id,)).fetchone()
        if old is not None:
            db.execute("ROLLBACK")
            assert old[0]==obs_id
            return ["duplicate",old[1],bool(old[2])]
        rev,current=check(db,obs_id)
        db.execute("INSERT INTO board VALUES(?,?,?,?)",(event_id,obs_id,rev,int(current)))
        if crash=="before_commit":os._exit(91)
        db.execute("COMMIT")
        if crash=="after_commit":os._exit(92)
        return ["committed",rev,current]
    finally:db.close()

def forced(path,obs,event,crash):
    pid=os.fork()
    if pid==0:
        try:publish(path,obs,event,crash)
        except BaseException:os._exit(120)
        os._exit(121)
    _,status=os.waitpid(pid,0)
    assert os.WIFEXITED(status) and os.WEXITSTATUS(status)==(91 if crash=="before_commit" else 92)

def current_view(path,event):
    db=connect(path)
    try:
        db.execute("BEGIN")
        obs,pub_rev,at_pub=db.execute("SELECT observed_id,publish_rev,current_at_publish FROM board WHERE id=?",(event,)).fetchone()
        current_rev,now=check(db,obs)
        stored=db.execute("SELECT observed_result,observed_rev FROM observations WHERE id=?",(obs,)).fetchone()
        db.execute("COMMIT")
        return {"observed":stored[0],"observed_rev":stored[1],"published_rev":pub_rev,
                "current_rev":current_rev,"current_at_publish":bool(at_pub),"currently_valid":now}
    finally:db.close()

def exact_current(state,original,op,args,expected,cls,directory):
    current=restore(state);old=restore(original);ref=reference_from_flat(current,cls)
    assert reference_snapshot(ref,directory)==state
    actual=getattr(ref,op)(**args)
    assert actual==current.operation(op,args)
    return (current.rootname,current.cwd)==(old.rootname,old.cwd) and actual==expected

def run(source,out):
    cls,directory=load_reference(source)
    rows=[];counts=collections.Counter();storage=0
    start=time.perf_counter();cpu_start=time.process_time();child_start=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory(prefix="x326-mock-board-") as td:
        for ident,seq in traces(source):
            for i,item in enumerate(seq):
                if item["op"] not in READ:continue
                op,args=item["op"],item["args"]
                original=item["before"];expected=item["output"];old=restore(original)
                for delay in DELAYS:
                    j=i+delay
                    if j>=len(seq):continue
                    event=digest([ident,i,delay]);obs=digest([ident,i,"observation"])
                    path=Path(td)/(event+".sqlite")
                    signature=scoped_signature(old,op,args)
                    init(path,(obs,op,enc(args),signature,digest(expected),0),original)
                    # Bad architecture: compute precheck now, let another world writer commit,
                    # then trust stale validation. No rows really sent to anyone.
                    with connect(path) as db:cached=check(db,obs)[1]
                    assert cached
                    later=seq[j]["after"]
                    move_head(path,later,0)
                    safe=exact_current(later,original,op,args,expected,cls,directory)
                    counts["cached_stale"]+=cached and not safe
                    # Actual process exit in atomic board transaction, either side of commit.
                    crash="before_commit" if counts["cases"]%2==0 else "after_commit"
                    forced(path,obs,event,crash)
                    counts[crash]+=1
                    answer=publish(path,obs,event)
                    expected_status="committed" if crash=="before_commit" else "duplicate"
                    assert answer==[expected_status,1,safe]
                    assert publish(path,obs,event)==["duplicate",1,safe]
                    current=current_view(path,event)
                    assert current["observed"]==digest(expected) and current["observed_rev"]==0
                    assert current["published_rev"]==current["current_rev"]==1
                    assert current["currently_valid"]==current["current_at_publish"]==safe
                    counts["safe_current"]+=safe;counts["stale_historical"]+=not safe;counts["duplicate_exact"]+=1
                    counts["cases"]+=1
                    row={"id":ident,"turn":item["turn"],"step":item["step"],"delay":delay,"event":event,"crash":crash,
                         "cached_claim_current":cached,"atomic_current":safe,"observed_result":digest(expected),"initial":digest(original),"published_state":digest(later)}
                    if j+1<len(seq):
                        # Another actual source event after publication: history remains immutable,
                        # live status may change. No assumption of permanently-current messages.
                        later2=seq[j+1]["after"]
                        move_head(path,later2,1)
                        safe2=exact_current(later2,original,op,args,expected,cls,directory)
                        view=current_view(path,event)
                        assert view["observed"]==digest(expected) and view["published_rev"]==1 and view["current_rev"]==2
                        assert view["current_at_publish"]==safe and view["currently_valid"]==safe2
                        counts["post_publication_views"]+=1
                        counts["static_false_current"]+=safe and not safe2
                        counts["static_needless_history"]+=not safe and safe2
                        counts["live_safe_current"]+=safe2
                        counts["live_historical"]+=not safe2
                        row.update(next_state=digest(later2),static_current=safe,live_current=safe2)
                    with connect(path) as db:
                        assert db.execute("SELECT COUNT(*) FROM board").fetchone()[0]==1
                        assert db.execute("SELECT COUNT(*) FROM observations").fetchone()[0]==1
                    counts["exact_once_board"]+=1
                    storage+=path.stat().st_size
                    rows.append(row)
    child_end=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=time.process_time()-cpu_start+child_end.ru_utime+child_end.ru_stime-child_start.ru_utime-child_start.ru_stime
    gates={"all_cases":counts["cases"]==121,"all_extra_views":counts["post_publication_views"]==73,
           "both_crash_windows":min(counts["before_commit"],counts["after_commit"])>=50,
           "cached_stale_exposed":counts["cached_stale"]>=20,
           "all_current_correct":counts["safe_current"]+counts["stale_historical"]==121,
           "exact_once":counts["duplicate_exact"]==counts["exact_once_board"]==121,
           "static_label_failure_exposed":counts["static_false_current"]>=1,
           "all_live_view_classified":counts["live_safe_current"]+counts["live_historical"]==73}
    report={"counts":dict(counts),"gates":gates,"database_bytes":storage,"wall_s":time.perf_counter()-start,"cpu_s":cpu}
    out.mkdir(parents=True,exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();run(a.source,a.output)
