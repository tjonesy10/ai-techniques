"""Seven-day subprocess/restart campaign, no model or real external effect."""
import json
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from benchmarks.persistent_worker.week_fixture import SEEDS,week
from runtime.persistent_worker import inspect

def write(p,v):p.write_text(json.dumps(v,sort_keys=True)+"\n")
def main(out):
    w,c=time.perf_counter(),time.process_time(); records=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for seed in SEEDS:
            db=root/f"{seed}.db"
            for day,events in enumerate(week(seed),1):
                fn=root/"events.json";write(fn,events)
                cmd=[sys.executable,"-m","runtime.persistent_worker",str(db),str(day),str(fn)]
                crashes=0
                before=None
                if day==5:
                    before=inspect(db)
                    p=subprocess.run(cmd+["--crash"],capture_output=True,timeout=20)
                    assert p.returncode==77 and inspect(db)==before
                    crashes=1
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=20,check=True)
                outcome=json.loads(p.stdout)
                after=inspect(db)
                retry=subprocess.run(cmd,capture_output=True,text=True,timeout=20,check=True)
                assert json.loads(retry.stdout)==outcome and inspect(db)==after
                records.append(dict(seed=seed,day=day,results=outcome,counts=after,crashes=crashes,
                                    rollback_counts=before if crashes else None,replay_equal=True))
            # conflicting retry: change the original source data request body
            bad=week(seed)[-1];bad[0]["rev"]=99; write(fn,bad)
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
            assert p.returncode!=0 and "day conflict" in p.stderr and inspect(db)==records[-1]["counts"]
            records[-1]["conflicting_replay_rejected"]=True
    write(Path(out),records)
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    print(json.dumps(dict(histories=len(SEEDS),days=len(records),decisions=sum(len(r["results"]) for r in records),
          child_cpu_s=r.ru_utime+r.ru_stime,child_peak_rss_kib=r.ru_maxrss,parent_cpu_s=time.process_time()-c,
          wall_s=time.perf_counter()-w)))
if __name__=="__main__":main(sys.argv[1])
