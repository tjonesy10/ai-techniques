import argparse
import datetime
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.workflow_dag import initialize, change, run, release, MODES
from benchmarks.workflow_dag.fixtures import CASES


def main(out):
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    t = time.perf_counter()
    rows = []
    with tempfile.TemporaryDirectory() as d:
        for name, updates, goal, _ in CASES:
            for mode in MODES:
                db = Path(d)/f"{name}-{mode}.db"
                initialize(db)
                old = run(db, mode)
                for u in updates:
                    change(db,u)
                if goal is not None:
                    change(db,{},goal)
                fresh = run(db,mode)
                prior = release(db,mode,"old",old)
                current = release(db,mode,"current",fresh)
                replay = release(db,mode,"current",fresh)
                forged = dict(fresh,report={"subtotal":0,"tax":0,"approved":True})
                collision = release(db,mode,"current",forged)
                with sqlite3.connect(db) as conn:
                    effects = conn.execute("SELECT * FROM effects ORDER BY op").fetchall()
                rows.append(dict(case=name,mode=mode,old=old,fresh=fresh,prior=prior,current=current,replay=replay,collision=collision,effects=effects))
        crashes=[]
        for mode in MODES:
            for phase in ("before","after"):
                db=Path(d)/f"crash-{mode}-{phase}.db"
                initialize(db)
                code="from src.workflow_dag import run; import sys; run(sys.argv[1],sys.argv[2],('subtotal',sys.argv[3]))"
                proc=subprocess.run([sys.executable,"-c",code,str(db),mode,phase],cwd=Path(__file__).resolve().parents[2],timeout=10)
                with sqlite3.connect(db) as conn:
                    committed=[s for s, in conn.execute("SELECT stage FROM receipts ORDER BY stage")]
                resumed=run(db,mode)
                first=release(db,mode,"finish",resumed)
                again=release(db,mode,"finish",resumed)
                with sqlite3.connect(db) as conn:
                    effects=conn.execute("SELECT * FROM effects").fetchall()
                crashes.append(dict(mode=mode,phase=phase,exit_code=proc.returncode,committed=committed,resumed=resumed,first=first,again=again,effects=effects))
    result=dict(started_at=start,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed_s=time.perf_counter()-t,rows=rows,crashes=crashes)
    out.mkdir(parents=True,exist_ok=True)
    (out/"report.json").write_text(json.dumps(result,separators=(",",":"))+"\n")
    print(len(rows),len(crashes),result["elapsed_s"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    main(p.parse_args().out)
