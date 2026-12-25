"""Local A-star work permits. A receipt is not semantic authority.

Single trusted dispatcher; worker/DB integrity assumed. The scheduling policy,
task payload, original epoch, and checkpoint digest are bound to each permit.
"""
import hashlib,heapq,json,os,sqlite3
from contextlib import closing

SCHEDULES=("fifo","rr","shortest","adaptive")
N=20
CAP=500
TEAM=300
QUANTUM=16
REVOKE={"j01","j07","j13","j19"}

def canon(x):return json.dumps(x,separators=(",",":"),sort_keys=True)
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def dist(a,b):return abs(a//N-b//N)+abs(a%N-b%N)
def neighbors(n,blocked):
    for a in (n-N,n+N,n-1,n+1):
        if 0<=a<N*N and dist(a,n)==1 and a not in blocked:yield a
def initial(j):
    s=str(j["start"])
    return {"frontier":{s:0},"best":{s:0},"parents":{s:None}}

def advance(task,checkpoint,quota):
    end=task["end"]; blocked=set(task["blocked"])
    f,b,p=({int(k):v for k,v in checkpoint[key].items()} for key in ("frontier","best","parents"))
    heap=[(g+dist(n,end),dist(n,end),n,g) for n,g in f.items()]
    heapq.heapify(heap);used=0;path=None
    while heap and used<quota:
        _,_,n,g=heapq.heappop(heap)
        if f.get(n)!=g:continue
        del f[n];used+=1
        if n==end:
            path=[n]
            while p[n] is not None:n=p[n];path.append(n)
            path.reverse();break
        for a in neighbors(n,blocked):
            if g+1<b.get(a,10**9):
                b[a]=f[a]=g+1;p[a]=n
                h=dist(a,end);heapq.heappush(heap,(g+1+h,h,a,g+1))
    if not f and path is None:raise ValueError("connected task exhausted")
    return {"frontier":{str(k):v for k,v in f.items()},"best":{str(k):v for k,v in b.items()},
            "parents":{str(k):v for k,v in p.items()}},used,path

def valid(task,path):
    return (type(path) is list and bool(path) and all(type(n) is int and 0<=n<N*N for n in path)
            and path[0]==task["start"] and path[-1]==task["end"] and len(set(path))==len(path)
            and not set(path).intersection(task["blocked"]) and all(dist(a,b)==1 for a,b in zip(path,path[1:])))

def connect(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=10)
    db.execute("PRAGMA foreign_keys=ON");return db
def initialize(path,jobs,policy):
    if policy not in SCHEDULES:raise ValueError("policy")
    with closing(connect(path)) as db:
        db.executescript("""
        CREATE TABLE config(policy TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,team TEXT NOT NULL,payload TEXT NOT NULL,epoch INTEGER DEFAULT 1,
            checkpoint TEXT NOT NULL,status TEXT DEFAULT 'open',result TEXT,last INTEGER DEFAULT 0);
        CREATE TABLE permit(seq INTEGER PRIMARY KEY,job TEXT REFERENCES jobs(id),binding TEXT NOT NULL,
            quota INTEGER NOT NULL,charge INTEGER NOT NULL,state TEXT NOT NULL,used INTEGER,output_hash TEXT,result TEXT,rotated INTEGER DEFAULT 0);
        CREATE UNIQUE INDEX pending ON permit(job) WHERE state='pending';
        """)
        db.execute("INSERT INTO config VALUES(?)",(policy,))
        db.executemany("INSERT INTO jobs(id,team,payload,checkpoint) VALUES(?,?,?,?)",
         [(j["id"],j["team"],canon(j),canon(initial(j))) for j in jobs])

def binding(policy,payload,checkpoint,quota):
    return digest(canon([policy,digest(payload),1,digest(checkpoint),quota]))

def reserve(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        policy=db.execute("SELECT policy FROM config").fetchone()[0]
        root,a,b=db.execute("SELECT COALESCE(SUM(charge),0),COALESCE(SUM(CASE WHEN team='A' THEN charge ELSE 0 END),0),COALESCE(SUM(CASE WHEN team='B' THEN charge ELSE 0 END),0) FROM permit JOIN jobs ON job=id").fetchone()
        left={"A":TEAM-a,"B":TEAM-b};choices=[]
        for j,t,p,c,last in db.execute("SELECT id,team,payload,checkpoint,last FROM jobs WHERE status='open' AND epoch=1 AND NOT EXISTS(SELECT 1 FROM permit WHERE job=jobs.id AND state='pending')"):
            q=min(QUANTUM,CAP-root,left[t])
            if q<=0:continue
            task=json.loads(p)
            if policy=="fifo":key=(j,)
            elif policy=="rr":key=(last,j)
            elif policy=="shortest":key=(dist(task["start"],task["end"]),j)
            else:key=(min(dist(int(n),task["end"]) for n in json.loads(c)["frontier"]),j)
            choices.append((key,j,p,c,q))
        if not choices:db.execute("ROLLBACK");return None
        _,j,p,c,q=min(choices)
        h=binding(policy,p,c,q)
        seq=db.execute("INSERT INTO permit(job,binding,quota,charge,state) VALUES(?,?,?,?,'pending')",(j,h,q,q)).lastrowid
        db.execute("UPDATE jobs SET last=? WHERE id=?",(seq,j))
        db.execute("COMMIT");return seq,j,p,c,q,h
    except BaseException:
        if db.in_transaction:db.execute("ROLLBACK")
        raise

def rotate_if_first(db,seq,job):
    if job not in REVOKE:return
    db.execute("BEGIN IMMEDIATE")
    try:
        if db.execute("SELECT COUNT(*) FROM permit WHERE job=?",(job,)).fetchone()[0]==1:
            db.execute("UPDATE jobs SET epoch=2,status='revoked' WHERE id=? AND epoch=1",(job,))
            db.execute("UPDATE permit SET rotated=1 WHERE seq=?",(seq,))
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:db.execute("ROLLBACK")
        raise

def settle(db,seq,h,checkpoint,used,path):
    db.execute("BEGIN IMMEDIATE")
    try:
        job,expected,quota,state=db.execute("SELECT job,binding,quota,state FROM permit WHERE seq=?",(seq,)).fetchone()
        p,c,epoch,status=db.execute("SELECT payload,checkpoint,epoch,status FROM jobs WHERE id=?",(job,)).fetchone()
        policy=db.execute("SELECT policy FROM config").fetchone()[0]
        if state!="pending" or h!=expected or h!=binding(policy,p,c,quota) or type(used)is not int or not 1<=used<=quota:
            raise ValueError("receipt binding")
        if path is None and used!=quota:raise ValueError("short nonterminal receipt")
        out=canon(checkpoint);answer=canon(path) if path is not None else None
        if epoch!=1:nextstatus="revoked"
        elif path is not None:
            nextstatus="released" if valid(json.loads(p),path) else "invalid"
        else:nextstatus="open"
        db.execute("UPDATE permit SET state='settled',used=?,charge=?,output_hash=?,result=? WHERE seq=?",
                   (used,used,digest(out),answer,seq))
        db.execute("UPDATE jobs SET checkpoint=?,status=?,result=? WHERE id=?",
                   (out,nextstatus,answer if nextstatus=="released" else None,job))
        db.execute("COMMIT");return nextstatus
    except BaseException:
        if db.in_transaction:db.execute("ROLLBACK")
        raise

def step(path,faulted=False,crash=False):
    with closing(connect(path)) as db:
        permit=reserve(db)
        if permit is None:return None
        seq,j,p,c,q,h=permit
        if faulted:rotate_if_first(db,seq,j)
        ck,used,answer=advance(json.loads(p),json.loads(c),q)
        if crash:
            print(canon({"seq":seq,"actual":used,"output_hash":digest(canon(ck)),"result":answer}),flush=True)
            os._exit(91)
        return seq,settle(db,seq,h,ck,used,answer)

def abandon_stopped(path,seq):
    with closing(connect(path)) as db:
        if db.execute("UPDATE permit SET state='abandoned' WHERE seq=? AND state='pending'",(seq,)).rowcount!=1:raise ValueError("not pending")

def snapshot(path):
    with closing(connect(path)) as db:
        return {"jobs":[list(r) for r in db.execute("SELECT id,team,payload,epoch,checkpoint,status,result,last FROM jobs ORDER BY id")],
                "permits":[list(r) for r in db.execute("SELECT seq,job,binding,quota,charge,state,used,output_hash,result,rotated FROM permit ORDER BY seq")]}
