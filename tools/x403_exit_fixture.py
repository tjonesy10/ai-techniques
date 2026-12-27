"""Actual local worker exits, separate SQLite provider and app."""
import itertools
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

STAGES=("before_effect","uncommitted","lost_ack","durable_receipt","settled")
def snap(p):
    with sqlite3.connect(p/"app.db") as db:
        app=list(db.execute("SELECT receipt,reserved,status FROM app").fetchone())
    with sqlite3.connect(p/"provider.db") as db:
        effects=[list(r) for r in db.execute("SELECT id,key FROM effects ORDER BY id")]
    return {"app":app,"effects":effects}

def worker(p,stage):
    a=sqlite3.connect(p/"app.db")
    b=sqlite3.connect(p/"provider.db")
    with a:
        a.execute("INSERT INTO app VALUES (NULL,1,'uncertain')")
    if stage=="before_effect": os._exit(71)
    b.execute("INSERT INTO effects VALUES (1,'original')")
    if stage=="uncommitted": os._exit(71)
    b.commit()
    if stage=="lost_ack": os._exit(71)
    with a:
        a.execute("UPDATE app SET receipt=1")
    if stage=="durable_receipt": os._exit(71)
    with a:
        a.execute("UPDATE app SET reserved=0,status='completed'")
    os._exit(71)

def run(binary,case):
    stage,profile,read,write,live,mode=case
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        with sqlite3.connect(p/"app.db") as db:
            db.execute("CREATE TABLE app(receipt INTEGER,reserved INTEGER,status TEXT)")
        with sqlite3.connect(p/"provider.db") as db:
            db.execute("CREATE TABLE effects(id INTEGER PRIMARY KEY,key TEXT)")
        rc=subprocess.run([sys.executable,__file__,"worker",d,stage],timeout=10).returncode
        before=snap(p)
        receipt,reserved,status=before["app"]
        retained=receipt is not None
        evidence="receipt" if retained else "unknown"
        if not retained and read and profile!="opaque":
            # Synchronous provider: predecessor process has exited, no pending work.
            receipt=1 if before["effects"] else None
            evidence="receipt" if receipt else "closed_absent"
        stable_live=profile=="stable" and live
        key=None;ack=None
        if status=="completed":
            decision="already_settled"
        else:
            decision=subprocess.run([binary],input=f"{mode}|{evidence}|{int(retained)}|{int(write)}|{int(stable_live)}\n",text=True,capture_output=True,check=True,timeout=10).stdout.strip()
            status="unknown"
            if decision=="settle": status="completed"
            elif decision=="deny": status="denied"
            elif decision.startswith("retry_"):
                key="original" if decision=="retry_same" else "new"
                with sqlite3.connect(p/"provider.db") as db:
                    if stable_live and key=="original" and before["effects"]: ack=1
                    else:
                        ack=2
                        db.execute("INSERT INTO effects VALUES (?,?)",(ack,key))
                receipt=ack;status="completed"
            elif decision!="hold": raise ValueError(decision)
            with sqlite3.connect(p/"app.db") as db:
                db.execute("UPDATE app SET receipt=?,reserved=?,status=?",(receipt,int(status=="unknown"),status))
        return dict(case=list(case),exit=rc,before=before,evidence=evidence,decision=decision,key=key,ack=ack,after=snap(p))

def main():
    if sys.argv[1]=="worker": worker(Path(sys.argv[2]),sys.argv[3])
    else:
        binary,out=sys.argv[1:]
        with open(out,"w") as f:
            for case in itertools.product(STAGES,("stable","query","opaque"),(False,True),(False,True),(False,True),("cached","stable","guarded")):
                f.write(json.dumps(run(binary,case),separators=(",",":"))+"\n")
if __name__=="__main__":main()
