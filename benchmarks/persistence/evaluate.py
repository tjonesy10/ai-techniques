"""Persist public X09 fixtures, inject lost acknowledgement, inspect raw rows."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.event_store import EventStore
from src.retraction import coarse
def local_module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
fixtures=local_module("retraction_fixtures","benchmarks/retraction/fixtures.py")
judge=local_module("memory_judge","benchmarks/memory/evaluate.py")

def canonical_independent(e):
    return json.dumps(e,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))
def expected_rows(events):
    return sorted((e["id"],e["key"],e["observed_at"],canonical_independent(e)) for e in events)
def inspect(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT id,key,observed,payload FROM events ORDER BY id").fetchall()
def rejects(store,events):
    try:
        store.append(events)
        return False
    except ValueError:
        return True
def invalid_controls():
    e={"id":"x","key":"x","op":"set","observed_at":1,"effective_at":1,"value":1}
    bad={"extra":dict(e,extra=1),"boolean_time":dict(e,observed_at=True),
         "unknown_op":dict(e,op="nope"),"missing_target":{k:v for k,v in dict(e,op="retract").items() if k!="value"},
         "non_scalar":dict(e,value={"x":1}),"timestamp_overflow":dict(e,effective_at=2**63),
         "empty_id":dict(e,id=""),"not_finite":dict(e,value=float("nan"))}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"events.db"
        store=EventStore(path)
        return {name:rejects(store,[x]) and inspect(path)==[] for name,x in bad.items()}
def case_run(c):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"events.db"
        events=c["events"]
        mid=len(events)//2
        crash=c["id"].endswith("-0")
        exit_code=None
        if crash:
            child=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--crash-worker",str(path)],
                                 input=json.dumps(events[:mid]),text=True,capture_output=True,timeout=5)
            exit_code=child.returncode
        else:
            EventStore(path).append(events[:mid])
        store=EventStore(path)
        initial_retention=inspect(path)==expected_rows(events[:mid])
        retry=store.append(events[:mid])
        inserted=store.append(events[mid:])
        store=EventStore(path)
        all_retry=store.append(reversed(events))
        retained=inspect(path)==expected_rows(events)
        exported=expected_rows(store.audit_export())==expected_rows(events)
        actual=store.query(c["query"])
        fresh=dict(events[0],id="new-event-for-rollback")
        conflict=dict(events[0],observed_at=events[0]["observed_at"]+1)
        collision=rejects(store,[fresh,conflict])
        atomic=inspect(path)==expected_rows(events) and inspect(EventStore(path).path)==expected_rows(events)
        return {"id":c["id"],"exact":judge.accepts(c["expected"],actual),"reference_agrees":judge.accepts(coarse(events,c["query"]),actual),
                "initial_retention":initial_retention,"retained":retained,"exported":exported,
                "retry_noop":retry==all_retry==0 and inserted==len(events)-mid,
                "collision_rejected":collision,"atomic":atomic,"crash_injected":crash,"crash_exit":exit_code,
                "answer":actual,"row_count":len(inspect(path)),
                "retained_sha256":hashlib.sha256(json.dumps(inspect(path),separators=(",",":")).encode()).hexdigest()}
def now():
    return datetime.now(timezone.utc).isoformat()
def evaluate():
    start=now()
    controls=invalid_controls()
    judge_controls={n:not judge.accepts(g,b) for n,g,b in judge.cheat_cases()}
    if not all(controls.values()) or not all(judge_controls.values()):
        raise RuntimeError("negative control failure")
    rows=[case_run(c) for c in fixtures.cases()]
    keys=("exact","reference_agrees","initial_retention","retained","exported","retry_noop","collision_rejected","atomic")
    metrics={k:sum(row[k] for row in rows) for k in keys}
    metrics.update(total=len(rows),crashes_expected=sum(row["crash_injected"] for row in rows),
                   crashes_observed=sum(row["crash_exit"]==97 for row in rows))
    paths=["benchmarks/retraction/fixtures.py","benchmarks/persistence/evaluate.py","src/event_store.py","src/retraction.py","src/memory.py","benchmarks/memory/evaluate.py"]
    return dict(started_at=start,completed_at=now(),split="development",environment={"python":platform.python_version(),"platform":platform.platform(),"sqlite":sqlite3.sqlite_version},
                hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},metrics=metrics,
                invalid_input_controls=controls,judge_controls=judge_controls,cases=rows,wall_power_w=None,total_energy_j=None)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path)
    p.add_argument("--crash-worker",type=Path)
    args=p.parse_args()
    if args.crash_worker:
        EventStore(args.crash_worker).append(json.load(sys.stdin))
        os._exit(97)
    if not args.out:
        p.error("--out required")
    r=evaluate()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(r,separators=(",",":"))+"\n")
    print(json.dumps({k:r[k] for k in ("metrics","invalid_input_controls","judge_controls")},indent=2))
