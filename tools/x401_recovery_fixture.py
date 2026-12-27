"""Separated SQLite mock provider and persisted app state, Rust decision process."""
import itertools
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

def run_case(binary, case):
    profile,initial,read,write,live,mode=case
    retained=initial=="retained"
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        with sqlite3.connect(p/"provider.db") as provider:
            provider.execute("CREATE TABLE sends (id INTEGER PRIMARY KEY, key TEXT, state TEXT)")
            provider.execute("INSERT INTO sends VALUES (1,'original',?)",("committed" if initial in ("retained","lost") else initial,))
        provider.close()
        with sqlite3.connect(p/"app.db") as app:
            app.execute("CREATE TABLE checkpoint (receipt INTEGER, reserved INTEGER, status TEXT)")
            app.execute("INSERT INTO checkpoint VALUES (?,1,'uncertain')",(1 if retained else None,))
        app.close()
        # Opening a replacement connection is a persisted restart boundary, not a killed process.
        provider=sqlite3.connect(p/"provider.db")
        app=sqlite3.connect(p/"app.db")
        receipt,reserved,_=app.execute("SELECT * FROM checkpoint").fetchone()
        evidence="receipt" if receipt else "unknown"
        if evidence=="unknown" and read and profile in ("stable","query"):
            state=provider.execute("SELECT state FROM sends WHERE id=1").fetchone()[0]
            if state=="committed":
                evidence="receipt"
                receipt=1
            elif state=="absent":
                evidence="closed_absent"
        live_stable=profile=="stable" and live
        raw=f"{mode}|{evidence}|{int(retained)}|{int(write)}|{int(live_stable)}\n"
        decision=subprocess.run([binary],input=raw,text=True,capture_output=True,timeout=10,check=True).stdout.strip()
        status="unknown"
        sends=[]
        ack=None
        if decision=="settle":
            if receipt is None: raise ValueError("fixture attempted settlement without receipt")
            status="completed"
        elif decision=="deny":
            status="denied"
        elif decision.startswith("retry_"):
            key="original" if decision=="retry_same" else "new"
            sends.append(key)
            state=provider.execute("SELECT state FROM sends WHERE id=1").fetchone()[0]
            if live_stable and key=="original" and state in ("pending","committed"):
                if state=="committed": ack=1
            else:
                with provider:
                    provider.execute("INSERT INTO sends VALUES (2,?,'committed')",(key,))
                ack=2
            if ack is not None:
                receipt=ack; status="completed"
        elif decision!="hold":
            raise ValueError(decision)
        with app:
            app.execute("UPDATE checkpoint SET receipt=?, reserved=?, status=?",(receipt,int(status=="unknown"),status))
        # Pending original can still commit after the replacement has acted.
        before=provider.execute("SELECT id,key,state FROM sends ORDER BY id").fetchall()
        with provider:
            provider.execute("UPDATE sends SET state='committed' WHERE state='pending'")
        after=provider.execute("SELECT id,key,state FROM sends ORDER BY id").fetchall()
        provider.close();app.close()
        with sqlite3.connect(p/"app.db") as reopened:
            final=reopened.execute("SELECT * FROM checkpoint").fetchone()
        reopened.close()
        return dict(case=case,evidence=evidence,decision=decision,attempts=sends,ack=ack,provider_before=before,provider_after=after,
                    final=list(final))
def main():
    binary,out=sys.argv[1:]
    cases=itertools.product(("stable","query","opaque"),("retained","lost","pending","absent"),(False,True),(False,True),(False,True),("cached","stable","guarded"))
    with open(out,"w") as f:
        for c in cases: f.write(json.dumps(run_case(binary,c),separators=(",",":"))+"\n")
if __name__=="__main__":main()
