"""Independent SQL-based acceptance audit, including raw SQLite publication rows."""
import copy, json, sqlite3, sys
from collections import defaultdict
from pathlib import Path
from derived_memory import digest
from evaluate import fixture,OPS

def reference(rows,change,rev,view):
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE t(id PRIMARY KEY,g,v,m)")
    db.executemany("INSERT INTO t VALUES (?,?,?,?)",[(k,*r) for k,r in rows.items()])
    if rev:
        assert change
        k,_,new=change
        db.execute("DELETE FROM t WHERE id=?",(k,))
        if new is not None:db.execute("INSERT INTO t VALUES (?,?,?,?)",(k,*new))
    op=OPS[view]
    if op=="bag": value=[r[0] for r in db.execute("SELECT v FROM t WHERE g=0 ORDER BY v")]
    else: value=db.execute(f"SELECT {op.upper()}(v) FROM t WHERE g=0").fetchone()[0]
    n=db.execute("SELECT count(*) FROM t").fetchone()[0]
    db.close()
    return digest(value),n

def audit(row,race=False,root=None):
    if race:
        rows,ch,_,_=fixture(6601,6*row["i"]+2); view=1; key="race"
    else:
        rows,ch,view,kind=fixture(row["seed"],row["i"]);key="p";assert kind==row["kind"]
    q,p=row["read"],row["publication"]
    assert q["answer"]==reference(rows,ch,0,view)[0] and q["view"]==view and q["rev"]==0
    assert p["key"]==key and p["query"]=="q" and p["answer"]==q["answer"]
    rev=p["revision"]
    assert rev in ((0,1) if race else (int(ch is not None),))
    actual,n=reference(rows,ch,rev,view)
    valid=actual==p["answer"]
    policy=p["policy"]
    expected={"prior":True,"revision":rev==0,"semantic":valid}[policy]
    assert p["accepted"]==int(expected)
    assert p["scans"]==(n if policy=="semantic" and rev else 0)
    expected_row=[key,"q",policy,rev,p["answer"],int(expected),p["scans"]]
    assert row["stored"]==[expected_row]
    if root:
        path=root/(f"race-{row['i']}.db" if race else f"{row['seed']}-{row['i']}-{policy}.db")
        db=sqlite3.connect(path)
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        assert db.execute("SELECT * FROM publications").fetchall()==[tuple(expected_row)]
        assert db.execute("SELECT rev FROM meta").fetchone()==(int(ch is not None),)
        db.close()
    return valid

def verify(data,root=None):
    stats=defaultdict(lambda:dict(correct=0,stale=0,false_denial=0,correct_denial=0,scans=0,elapsed=0.0))
    assert len(data["cases"])==288 and len(data["races"])==24
    assert len({(r["seed"],r["i"],r["publication"]["policy"]) for r in data["cases"]})==288
    for row in data["cases"]:
        valid=audit(row,root=root); p=row["publication"]
        s=stats[p["policy"]]
        s["correct" if p["accepted"] and valid else "stale" if p["accepted"] else "false_denial" if valid else "correct_denial"]+=1
        s["scans"]+=p["scans"];s["elapsed"]+=row["elapsed"]
    race_revs=defaultdict(int)
    for row in data["races"]:
        audit(row,True,root);race_revs[row["publication"]["revision"]]+=1
    rejected=0
    for field,value in (("revision",999),("answer","bad"),("accepted",2),("query","bad"),("scans",-1),("key","bad")):
        row=copy.deepcopy(data["cases"][0]);row["publication"][field]=value
        try:audit(row)
        except AssertionError:rejected+=1
        else:raise AssertionError(field)
    return dict(policies=stats,race_revisions=race_revs,corruptions_rejected=rejected)
if __name__=="__main__":
    print(json.dumps(verify(json.load(open(sys.argv[1])),Path(sys.argv[2]) if len(sys.argv)>2 else None),indent=2))
