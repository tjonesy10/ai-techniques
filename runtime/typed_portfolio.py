"""Trusted local adapters. Artifact receipt != checked semantic release."""
from contextlib import closing
from dataclasses import dataclass
from itertools import combinations
from collections import deque
import json
from runtime import compute_credit as credit

VERSION = "typed-v1"
QUOTES = {"cheap": 2, "exact": 5}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)

@dataclass(frozen=True)
class Task:
    id: str
    team: str
    kind: str
    inputs: dict
    epoch: int = 1

def job(task, stage):
    payload = canonical({"task": task.id, "kind": task.kind, "inputs": task.inputs,
                         "epoch": task.epoch, "adapter": stage, "version": VERSION})
    return credit.Job(task.id + ":" + stage, task.team, payload, QUOTES[stage])

def setup(path, caps, tasks):
    credit.initialize(path, caps, [job(t,s) for t in tasks for s in QUOTES])
    with closing(credit.connect(path)) as db:
        db.executescript("""
        CREATE TABLE authority(task TEXT PRIMARY KEY,epoch INTEGER NOT NULL);
        CREATE TABLE decisions(job TEXT PRIMARY KEY REFERENCES published(job),
                               state TEXT NOT NULL);
        CREATE TABLE releases(task TEXT PRIMARY KEY REFERENCES authority(task),
                              job TEXT UNIQUE NOT NULL REFERENCES published(job),
                              epoch INTEGER NOT NULL,result TEXT NOT NULL);
        """)
        db.executemany("INSERT INTO authority VALUES(?,?)", [(t.id,t.epoch) for t in tasks])

def rotate(path, task):
    with closing(credit.connect(path)) as db:
        cur=db.execute("UPDATE authority SET epoch=epoch+1 WHERE task=?",(task.id,))
        if cur.rowcount!=1: raise ValueError("unknown authority")

def propose(payload, units):
    p=json.loads(payload)
    if p["version"]!=VERSION or QUOTES[p["adapter"]]!=units:
        raise ValueError("adapter binding")
    i=p["inputs"]; exact=p["adapter"]=="exact"
    if p["kind"]=="path":
        candidate=[i["start"],i["end"]]
        if exact:
            queue=deque([[i["start"]]]); seen={i["start"]}
            candidate=None
            while queue:
                trail=queue.popleft()
                if trail[-1]==i["end"]:
                    candidate=trail; break
                for a,b in i["edges"]:
                    if a==trail[-1] and b not in seen:
                        seen.add(b); queue.append(trail+[b])
    elif p["kind"]=="subset":
        candidate=[0]
        if exact:
            candidate=next((list(c) for n in range(1,len(i["values"])+1)
                            for c in combinations(range(len(i["values"])),n)
                            if sum(i["values"][k] for k in c)==i["target"]),None)
    elif p["kind"]=="memory":
        deleted={e["target"] for e in i["events"] if e["type"]=="retract"} if exact else set()
        e=next((e for e in reversed(i["events"]) if e["type"]=="set"
                and e["key"]==i["key"] and e["id"] not in deleted),None)
        candidate=[e["id"],e["value"]] if e else None
    else: raise ValueError("unknown kind")
    return canonical({"payload":p,"answer":candidate})

def valid(task, answer):
    i=task.inputs
    if not isinstance(answer,list) or not answer: return False
    if task.kind=="path":
        return (all(type(x) is int for x in answer) and answer[0]==i["start"]
                and answer[-1]==i["end"] and len(answer)==len(set(answer))
                and all([a,b] in i["edges"] for a,b in zip(answer,answer[1:])))
    if task.kind=="subset":
        return (all(type(x) is int and 0<=x<len(i["values"]) for x in answer)
                and len(set(answer))==len(answer)
                and sum(i["values"][x] for x in answer)==i["target"])
    if task.kind=="memory":
        active={}
        for event in i["events"]:
            if event["type"]=="set": active[event["id"]]=event
            else: active.pop(event["target"],None)
        expected=next((x for x in reversed(list(active.values())) if x["key"]==i["key"]),None)
        return expected is not None and answer==[expected["id"],expected["value"]]
    return False

def artifact(path,task,stage):
    return credit.submit(path,job(task,stage),work_fn=propose)

def release(path,task,stage,checked=True):
    j=job(task,stage)
    with closing(credit.connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            credit.registered(db,j)
            epoch=db.execute("SELECT epoch FROM authority WHERE task=?",(task.id,)).fetchone()[0]
            old=db.execute("SELECT job,epoch,result FROM releases WHERE task=?",(task.id,)).fetchone()
            if old:
                db.execute("COMMIT")
                return {"state":"historical" if old[1]!=epoch else "replay","answer":json.loads(old[2])}
            r=db.execute("SELECT result FROM published WHERE job=?",(j.id,)).fetchone()
            if not r: raise ValueError("no artifact")
            output=json.loads(r[0])
            if output["payload"]!=json.loads(j.payload): raise ValueError("artifact binding")
            state="released"
            if checked:
                if epoch!=task.epoch: state="revoked"
                elif not valid(task,output["answer"]): state="invalid"
            db.execute("INSERT OR REPLACE INTO decisions VALUES(?,?)",(j.id,state))
            if state=="released":
                db.execute("INSERT INTO releases VALUES(?,?,?,?)",
                           (task.id,j.id,task.epoch,canonical(output["answer"])))
            db.execute("COMMIT")
            return {"state":state,"answer":output["answer"]}
        except BaseException:
            if db.in_transaction: db.execute("ROLLBACK")
            raise

def snapshot(path):
    s=credit.snapshot(path)
    with closing(credit.connect(path)) as db:
        for table,order in (("authority","task"),("decisions","job"),("releases","task")):
            s[table]=[list(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY {order}")]
    return s
