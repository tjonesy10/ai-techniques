"""Run a bounded local post-dispatch test; oracle does not call implementation."""
import argparse
import itertools
import json
import multiprocessing as mp
import pathlib
import sqlite3
import sys
import tempfile
import threading
import time

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runtime/verified/adapters"))
from receipt_release_fixture import LOCAL, PROVIDER, connect, publish_receipt

KEY="tenant-A/scope-A/request-7"
PAYLOAD=b"synthetic-payload"
CASES=tuple(itertools.product((False,True),(False,True),(1,99,2,3)))
def seed(l,p,prior,read):
    with connect(l,LOCAL) as c:
        c.execute("INSERT INTO dispatch VALUES(?,?)",(KEY,PAYLOAD))
        if prior: c.execute("INSERT INTO receipt VALUES(?,?,?,?)",(KEY,1,PAYLOAD,1))
    with connect(p,PROVIDER) as c:
        c.executemany("INSERT INTO observed VALUES(?,?,?)",[(1,KEY,PAYLOAD),(2,"other-key",PAYLOAD),(3,KEY,b"wrong-payload"),(4,KEY,PAYLOAD)])
        c.execute("INSERT INTO grants VALUES(?,?,?)",(KEY,int(read),2))

def receipt(l):
    with sqlite3.connect(l) as c:
        return [dict(key=k,seq=s,payload=v.hex(),first_read_rev=r) for k,s,v,r in c.execute("SELECT * FROM receipt")]
def mutate(l,p):
    n=0
    for db,sqls in [(l,["UPDATE receipt SET seq=4","DELETE FROM receipt","UPDATE dispatch SET payload=x'01'","DELETE FROM dispatch"]),(p,["UPDATE observed SET payload=x'01'","DELETE FROM observed"])]:
        with sqlite3.connect(db) as c:
            for sql in sqls:
                try:c.execute(sql)
                except sqlite3.IntegrityError:n+=1
    return n
def grant(p,ok,rev):
    with sqlite3.connect(p) as c:c.execute("UPDATE grants SET read_ok=?,rev=? WHERE k=?",(int(ok),rev,KEY))
def worker(l,p,seq):
    publish_receipt(l,p,KEY,PAYLOAD,seq,crash=True)
def run():
    for prior,read,seq in CASES:
        with tempfile.TemporaryDirectory() as td:
            l,p=(str(pathlib.Path(td)/x) for x in ("local.db","provider.db"))
            seed(l,p,prior,read)
            first=publish_receipt(l,p,KEY,PAYLOAD,seq)
            before=receipt(l)
            grant(p,False,3)
            revoked=publish_receipt(l,p,KEY,PAYLOAD,1)
            assert receipt(l)==before
            grant(p,True,4)
            restored=publish_receipt(l,p,KEY,PAYLOAD,1)
            duplicate_id=publish_receipt(l,p,KEY,PAYLOAD,4)
            final=receipt(l)
            rejected=mutate(l,p)
            assert receipt(l)==final
            yield dict(kind="matrix",prior=prior,read=read,seq=seq,first=first,before=before,revoked=revoked,
                       restored=restored,duplicate_id=duplicate_id,final=final,mutations=rejected)
    for prior in (False,True):
        for read_after in (False,True):
            with tempfile.TemporaryDirectory() as td:
                l,p=(str(pathlib.Path(td)/x) for x in ("local.db","provider.db"))
                seed(l,p,prior,True)
                proc=mp.get_context("spawn").Process(target=worker,args=(l,p,1));proc.start();proc.join(10)
                if proc.is_alive():proc.kill();proc.join();raise TimeoutError
                grant(p,read_after,3)
                out=publish_receipt(l,p,KEY,PAYLOAD,1)
                yield dict(kind="crash",prior=prior,read_after=read_after,exit=proc.exitcode,final=receipt(l),release=out)
    # Force real write-lock overlap. Start revocation only after release holds provider lock.
    for prior in (False,True):
        for after in (False,True):
            with tempfile.TemporaryDirectory() as td:
                l,p=(str(pathlib.Path(td)/x) for x in ("local.db","provider.db"))
                seed(l,p,prior,True)
                busy=[];err=[];done=threading.Event();started=threading.Event()
                def revoke():
                    try:
                        with sqlite3.connect(p,isolation_level=None,timeout=0) as c:
                            try:c.execute("BEGIN IMMEDIATE")
                            except sqlite3.OperationalError as e:
                                if e.sqlite_errorcode!=sqlite3.SQLITE_BUSY:raise
                                busy.append(True)
                                started.set()
                                c.execute("PRAGMA busy_timeout=5000");c.execute("BEGIN IMMEDIATE")
                            else:started.set()
                            c.execute("UPDATE grants SET read_ok=0,rev=3 WHERE k=?",(KEY,));c.execute("COMMIT")
                    except Exception as e:err.append(str(e));started.set()
                    finally:done.set()
                th=threading.Thread(target=revoke)
                if not after:th.start();th.join(6)
                def hook():
                    th.start()
                    if not started.wait(5):raise TimeoutError
                    if done.is_set():raise AssertionError("revocation completed while lock held")
                result=publish_receipt(l,p,KEY,PAYLOAD,1,hook if after else None)
                th.join(6)
                assert not th.is_alive() and not err
                post=publish_receipt(l,p,KEY,PAYLOAD,1)
                yield dict(kind="contention",prior=prior,after=after,busy=len(busy),release=result,post=post,final=receipt(l))

def exact(first,release):
    return {"status":"settled","key":KEY,"seq":1,"payload":PAYLOAD.hex(),"first_read_rev":first,"release_read_rev":release}
def hold():return {"status":"hold_read"}
def stored(first):return [dict(key=KEY,seq=1,payload=PAYLOAD.hex(),first_read_rev=first)]
def oracle():
    for prior,read,seq in CASES:
        valid=read and seq==1
        rev=1 if prior else 2 if valid else 4
        first=exact(rev,2) if valid else hold() if not read else {"status":"invalid_evidence"}
        yield dict(kind="matrix",prior=prior,read=read,seq=seq,first=first,before=stored(rev) if prior or valid else [],
                   revoked=hold(),restored=exact(rev,4),duplicate_id={"status":"conflict"},final=stored(rev),mutations=6)
    for prior in (False,True):
        for read_after in (False,True):
            rev=1 if prior else 2
            yield dict(kind="crash",prior=prior,read_after=read_after,exit=94,final=stored(rev),release=exact(rev,3) if read_after else hold())
    for prior in (False,True):
        for after in (False,True):
            rev=1 if prior else 2
            yield dict(kind="contention",prior=prior,after=after,busy=int(after),release=exact(rev,2) if after else hold(),
                       post=hold(),final=stored(rev) if prior or after else [])
def audit(rows):
    assert len(rows)==24
    for got,want in zip(rows,oracle(),strict=True):assert got==want,(got,want)
def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['run','audit']);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    start=time.process_time();wall=time.perf_counter()
    if a.mode=='run':
        with a.output.open('w') as f:
            for row in run():f.write(json.dumps(row,sort_keys=True)+'\n');f.flush()
    rows=[json.loads(s) for s in a.output.read_text().splitlines()]
    audit(rows)
    bad=0
    for field,val in [('revoked',{'status':'settled'}),('mutations',0),('final',[])]:
        modified=rows.copy();modified[0]=dict(modified[0],**{field:val})
        try:audit(modified)
        except AssertionError:bad+=1
    metrics=dict(cases=len(rows),matrix=16,crashes=sum(r.get('exit')==94 for r in rows),
        real_busy=sum(r.get('busy',0) for r in rows),mutation_rejections=sum(r.get('mutations',0) for r in rows),
        corruptions_rejected=bad,revoked_holds=sum(r.get('revoked')==hold() for r in rows),
        baseline_cached_disclosure=sum(r['kind']=='matrix' and r['prior'] and not r['read'] for r in rows),
        restored=sum(r.get('restored',{}).get('status')=='settled' for r in rows))
    metrics['gates']=[len(rows)==24,metrics['crashes']==4,metrics['real_busy']==2,metrics['mutation_rejections']==96,
                      metrics['corruptions_rejected']==3,metrics['revoked_holds']==16,metrics['restored']==16]
    metrics['gates_passed']=sum(metrics['gates'])
    metrics['wall_s']=time.perf_counter()-wall;metrics['parent_cpu_s']=time.process_time()-start
    print(json.dumps(metrics,sort_keys=True))
if __name__=='__main__':main()
