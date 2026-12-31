"""Closed-catalog causal evidence acquisition; no external intervention."""
from __future__ import annotations
import argparse
import hashlib
import hmac
import itertools
import json
import os
import sqlite3
import tempfile
import time
from pathlib import Path

SETTINGS = [(1,1,1), (1,3,1), (3,1,3), (3,3,3)]
FUN = ("AND", "OR", "XOR")
FLAGS = tuple(itertools.product((0,1), repeat=2))
QUERIES = ("X", "Z", "J")
PERMS = (QUERIES, ("X","Z"), ("X",), ("Z",), ())
KEY = b"X584-public-synthetic-source-only"

def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(",",":"))

def sign(v):
    return hmac.new(KEY, canonical(v).encode(), hashlib.sha256).hexdigest()

def distribution(case, flags, query):
    """Integer numerator out of 128, root enumeration, not model inference."""
    p,q,n = case["setting"]
    results=[]
    for value in (0,1):
        total=0
        for u,v,e in itertools.product((0,1),repeat=3):
            x=value if query in ("X","J") else u
            z=value if query in ("Z","J") else v
            a=x if flags[0] else u
            b=z if flags[1] else v
            f={"AND":a&b,"OR":a|b,"XOR":a^b}[case["fn"]]
            if f ^ e:
                total+=(p if u else 4-p)*(q if v else 4-q)*(n if e else 8-n)
        results.append(total)
    return results

def label(pair):
    return (pair[1]>pair[0])-(pair[1]<pair[0])

def cohort():
    for idx,(setting,fn,flags,target,perm) in enumerate(itertools.product(SETTINGS,FUN,FLAGS,QUERIES,range(5))):
        for rev in (1,2):
            yield dict(id=str(idx),revision=rev,setting=setting,fn=fn,
                       flags=flags if rev==1 else tuple(1-x for x in flags),
                       target=target,allowed=PERMS[(perm+rev-1)%5])

def receipt(case, query):
    body=dict(id=case["id"],revision=case["revision"],q=query,pair=distribution(case,case["flags"],query))
    return dict(body,mac=sign(body))

class Worker:
    def __init__(self, path):
        self.db=sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS current(id TEXT PRIMARY KEY, revision INTEGER, context TEXT);
            CREATE TABLE IF NOT EXISTS evidence(id TEXT, revision INTEGER, q TEXT, payload TEXT, PRIMARY KEY(id,revision,q));
            CREATE TABLE IF NOT EXISTS decision(id TEXT, revision INTEGER, payload TEXT, PRIMARY KEY(id,revision));
        """)
    def context(self, case):
        # The solver sees no true flags.
        ctx={k:v for k,v in case.items() if k!="flags"}
        with self.db:
            found=self.db.execute("SELECT revision,context FROM current WHERE id=?",(ctx["id"],)).fetchone()
            if found and (found[0]>ctx["revision"] or (found[0]==ctx["revision"] and found[1]!=canonical(ctx))):
                raise ValueError("invalid revision")
            self.db.execute("INSERT OR REPLACE INTO current VALUES (?,?,?)",(ctx["id"],ctx["revision"],canonical(ctx)))
        return ctx
    def admit(self,r,crash=False):
        if set(r)!={"id","revision","q","pair","mac"}: return False
        b={k:v for k,v in r.items() if k!="mac"}
        if not hmac.compare_digest(sign(b),r["mac"]):return False
        with self.db:
            row=self.db.execute("SELECT revision,context FROM current WHERE id=?",(r["id"],)).fetchone()
            if not row or row[0]!=r["revision"] or r["q"] not in json.loads(row[1])["allowed"]:return False
            old=self.db.execute("SELECT payload FROM evidence WHERE id=? AND revision=? AND q=?",(r["id"],r["revision"],r["q"])).fetchone()
            if old:return old[0]==canonical(r)
            self.db.execute("INSERT INTO evidence VALUES (?,?,?,?)",(r["id"],r["revision"],r["q"],canonical(r)))
            if crash:os._exit(73)
        return True
    def evidence(self,ctx):
        return [json.loads(r[0]) for r in self.db.execute("SELECT payload FROM evidence WHERE id=? AND revision=? ORDER BY rowid",(ctx["id"],ctx["revision"]))]
    def publish(self,ctx,record):
        with self.db:
            current=self.db.execute("SELECT revision,context FROM current WHERE id=?",(ctx["id"],)).fetchone()
            if current!=(ctx["revision"],canonical(ctx)):return False
            self.db.execute("INSERT OR REPLACE INTO decision VALUES (?,?,?)",(ctx["id"],ctx["revision"],canonical(record)))
        return True
    def current_decision(self,idx):
        row=self.db.execute("SELECT d.payload FROM decision d JOIN current c ON d.id=c.id AND d.revision=c.revision WHERE d.id=?",(idx,)).fetchone()
        return json.loads(row[0]) if row else None

def solve(w,case,arm):
    ctx=w.context(case)
    old=w.evidence(ctx)
    candidate=list(FLAGS)
    for r in old:
        candidate=[f for f in candidate if distribution(ctx,f,r["q"])==r["pair"]]
    seen={r["q"] for r in old}
    table={f:{q:tuple(distribution(ctx,f,q)) for q in QUERIES} for f in FLAGS}
    def lab(f):return label(table[f][ctx["target"]])
    while candidate and len({lab(f) for f in candidate})>1 and len(seen)<2:
        avail=[q for q in ctx["allowed"] if q not in seen]
        if not avail:break
        if arm=="active":
            def score(q):
                groups={}
                for f in candidate:groups.setdefault(table[f][q],[]).append(f)
                return sum(len(g) for g in groups.values() if len({lab(f) for f in g})>1)
            query=min(avail,key=score)
        else:query=avail[0]
        r=receipt(case,query)
        if not w.admit(r):raise RuntimeError("source receipt rejected")
        candidate=[f for f in candidate if table[f][query]==tuple(r["pair"])]
        seen.add(query)
    labels={lab(f) for f in candidate}
    record=dict(id=ctx["id"],revision=ctx["revision"],label=next(iter(labels)) if len(labels)==1 else None,
                candidates=candidate,evidence=w.evidence(ctx))
    if not w.publish(ctx,record):raise RuntimeError("stale publication")
    return record

def run():
    result={}
    with tempfile.TemporaryDirectory(prefix="x584-") as d:
        for arm in ("active","fixed"):
            start=time.process_time();wall=time.monotonic()
            w=Worker(Path(d)/f"{arm}.sqlite")
            rows=[]
            for c in cohort():
                if c["revision"]==2:
                    prev=w.current_decision(c["id"])
                    assert prev is not None and prev["revision"]==1
                w.context(c)
                assert w.current_decision(c["id"]) is None
                rows.append(solve(w,c,arm))
            w.db.close()
            result[arm]=dict(rows=rows,cpu_s=time.process_time()-start,wall_s=time.monotonic()-wall)
        # Mutation and actual interruption controls use same runtime, separate DB.
        c=next(iter(cohort())); w=Worker(Path(d)/"controls.sqlite")
        ctx=w.context(c); r=receipt(c,"X"); assert w.admit(r)
        bad=[]
        def checked(body):
            body=dict(body);body.pop("mac",None);return dict(body,mac=sign(body))
        bad.append(not w.admit(dict(r,pair=[0,0])))
        bad.append(not w.admit(checked(dict(r,id="unknown"))))
        bad.append(not w.admit(checked(dict(r,revision=0))))
        bad.append(not w.admit(checked(dict(r,pair=[0,0]))))
        c2=dict(c,revision=2,allowed=())
        ctx2=w.context(c2)
        bad.append(not w.admit(receipt(c2,"X")))
        bad.append(w.current_decision(c["id"]) is None and not w.publish(ctx,{"label":1}))
        duplicate=w.context(dict(c2,revision=3,allowed=QUERIES))
        exact=receipt(dict(c2,revision=3,allowed=QUERIES),"X")
        duplicate_ok=w.admit(exact) and w.admit(exact) and len(w.evidence(duplicate))==1
        w.db.close()
        recoveries=[]
        for i,c in enumerate(itertools.islice((c for c in cohort() if c["allowed"]),12)):
            path=Path(d)/f"crash{i}.sqlite";w=Worker(path);ctx=w.context(c);w.db.close()
            r=receipt(c,c["allowed"][0]);pid=os.fork()
            if pid==0:
                w=Worker(path);w.admit(r,crash=True);os._exit(74)
            _,status=os.waitpid(pid,0)
            w=Worker(path);before=w.evidence(ctx);ok=w.admit(r);again=w.admit(r);after=w.evidence(ctx)
            recoveries.append(dict(exit=os.waitstatus_to_exitcode(status),before=before,after=after,expected=r,ok=ok,again=again))
            w.db.close()
        result["controls"]=dict(rejected=bad,duplicate=duplicate_ok,recoveries=recoveries)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",required=True);a=p.parse_args()
    Path(a.output).write_text(canonical(run())+"\n")
