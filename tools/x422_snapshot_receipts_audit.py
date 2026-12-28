"""Independent schedule/SQL outcome recount; no candidate implementation import."""
import itertools
import json
import sqlite3
import sys
import time
from pathlib import Path

def audit(rows):
    expected=list(itertools.product((False,True),(False,True),("*","a","b"),("none","data","ddl")))
    assert len(rows)==len(expected)
    counts={"cases":0,"accepted":0,"stale_data":0,"stale_ddl":0,"mutations_rejected":0,"wrong_rejected":0,"cross_rejected":0,"replays":0,"intervening_commits":0}
    for n,(row,(a,b,plan,schedule)) in enumerate(zip(rows,expected)):
        assert (row["i"],row["a"],row["b"],row["plan"],row["schedule"])==(n,a,b,plan,schedule)
        with sqlite3.connect(":memory:") as con:
            con.execute("CREATE TABLE t(a INTEGER%s,b INTEGER%s)" % (" NOT NULL" if a else "", " NOT NULL" if b else ""))
            con.execute("INSERT INTO t VALUES(0,0)")
            catalog=[list(p[1:4]) for p in con.execute("PRAGMA table_info(t)")]
            value=con.execute("SELECT COUNT("+plan+") FROM t").fetchone()[0]
            old=row["receipt"]; alternate=row["alternate"]
            assert old["value"]==alternate["value"]==value
            assert old["catalog"]==alternate["catalog"]==catalog
            assert old["schema"]==alternate["schema"]==3 and old["rev"]==alternate["rev"]==1
            assert old["db"]==alternate["db"]==f"db-{n}"
            assert old["request"]==alternate["request"]==f"req-{n}"
            assert old["scope"]==alternate["scope"]=="synthetic-analytics"
            assert old["plan"]==plan and alternate["plan"]!=plan
            assert row["alternate_status"]=="mismatch" and row["cross"]=="mismatch"
            assert row["mutations"]==dict.fromkeys(("value","plan","catalog","rev","scope","request","db","sql_hash"),"invalid")
            if schedule=="data": con.execute("INSERT INTO t VALUES(1,1)")
            elif schedule=="ddl": con.execute("ALTER TABLE t ADD COLUMN extra INTEGER")
            assert row["current_value"]==con.execute("SELECT COUNT("+plan+") FROM t").fetchone()[0]
            assert row["current"]==dict(db=f"db-{n}",rev=1+int(schedule!="none"),schema=3+int(schedule=="ddl"),catalog=[list(p[1:4]) for p in con.execute("PRAGMA table_info(t)")])
            if schedule=="none":
                assert (row["decision"],row["replay"],row["accepted_rows"])==("accepted","replay",1)
                counts["accepted"]+=1; counts["replays"]+=1
            else:
                assert (row["decision"],row["replay"],row["accepted_rows"])==("stale","stale",0)
                counts["stale_"+schedule]+=1; counts["intervening_commits"]+=1
        counts["cases"]+=1;counts["mutations_rejected"]+=8;counts["wrong_rejected"]+=1;counts["cross_rejected"]+=1
    return counts

def main(path):
    w,c=time.perf_counter(),time.process_time()
    rows=json.loads(Path(path).read_text()); counts=audit(rows)
    rejected=0
    for kind in ("decision","snapshot","acceptance"):
        copy=json.loads(json.dumps(rows))
        if kind=="decision": copy[0]["decision"]="stale"
        elif kind=="snapshot": copy[1]["receipt"]["value"]=2
        else: copy[0]["accepted_rows"]=2
        try: audit(copy)
        except AssertionError: rejected+=1
    gates=[counts["cases"]==36,counts["wrong_rejected"]==counts["cross_rejected"]==36,
           counts["mutations_rejected"]==288,counts["accepted"]==12 and counts["stale_data"]==counts["stale_ddl"]==12,
           counts["replays"]==12,counts["intervening_commits"]==24,rejected==3]
    print(json.dumps(dict(counts=counts,controls_rejected=rejected,gates=gates,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w)))
    assert all(gates)
if __name__=="__main__": main(sys.argv[1])
